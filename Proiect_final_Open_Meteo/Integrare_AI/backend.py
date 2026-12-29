"""Cloud simulat: păstrează seriile în SQLite și caută drift pe ET0."""
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import math
import sqlite3
import sys

from date import IP, ORE, PORT_BACKEND, UNITATI, ZI, SURSA
from contract_ai import ZI_CUNOSCUTA, ZI_TINTA, ET0, valideaza_istoric


def are_drift(abateri):
    if len(abateri) != 6 or None in abateri:
        return False
    pasi = [b - a for a, b in zip(abateri, abateri[1:])]
    aceeasi_directie = min(pasi) > 0 or max(pasi) < 0
    schimbare = round(abs(abateri[-1] - abateri[0]), 4)
    return aceeasi_directie and schimbare >= 0.08


def salveaza(db, p):
    senzor, nr = p["senzor"], p["nr"]
    stare, valoare = p["stare"], p["valoare"]
    if (type(nr) is not int or not 1 <= nr <= 24 or p["timestamp"] != ORE[nr - 1]
            or p["sursa"] != SURSA or p["unitate"] != UNITATI[senzor] or stare not in ("OK", "LIPSA", "SPIKE")
            or (stare == "LIPSA") != (valoare is None)
            or (valoare is not None and (type(valoare) not in (int, float)
                                         or not math.isfinite(valoare)))):
        raise ValueError("Citire invalidă.")

    abatere = None
    drift = inceput = False
    if senzor == "et0" and stare == "OK":
        reper = float(ZI[nr - 1]["et0"])  # Referință cunoscută din replay; nu este o măsurare independentă.
        abatere = round(valoare - reper, 4)
        istoric = db.execute(
            "SELECT abatere, drift FROM citiri WHERE senzor='et0' "
            "AND nr BETWEEN ? AND ? ORDER BY nr", (nr - 5, nr - 1)
        ).fetchall()
        drift = are_drift([r[0] for r in istoric] + [abatere])
        inceput = drift and not istoric[-1][1]  # O alertă pe episod.

    with db:
        db.execute("INSERT INTO citiri VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (senzor, nr, p["timestamp"], valoare, p["unitate"], stare, abatere, drift, p["sursa"]))
    print(f"[CLOUD] Salvat | {senzor:11} | {p['timestamp']} | {valoare} {p['unitate']}", flush=True)
    if inceput:
        print(f"[CLOUD] DRIFT | ET0 | {p['timestamp'][11:16]} | abatere {abatere:+.2f} mm")


def salveaza_predictie(db,p):
    istoric=valideaza_istoric(p["istoric"])
    if (p["data_cunoscuta"]!=str(ZI_CUNOSCUTA) or p["data_tinta"]!=str(ZI_TINTA)
            or p["sursa"]!=SURSA or p["et0_regula"]!=istoric[-1][ET0]
            or type(p["et0_ai"]) not in (int,float) or not math.isfinite(p["et0_ai"])
            or p["et0_ai"]<0 or not isinstance(p["model"],str)):
        raise ValueError("Predicție invalidă.")
    # Backend-ul nu execută modelul; primește rezultatul calculat la edge.
    with db:
        db.executemany("INSERT INTO istoric_zilnic VALUES (?,?)",[(r["data"],json.dumps(r)) for r in p["istoric"]])
        db.execute("INSERT INTO predictii VALUES (?,?,?,?,?,?)",
                   (p["data_cunoscuta"],p["data_tinta"],p["et0_ai"],p["et0_regula"],p["model"],p["sursa"]))
    print(f"[CLOUD-AI] Salvată predicția pentru {p['data_tinta']} | ET0 {p['et0_ai']:.3f} mm/zi",flush=True)


class Receptor(BaseHTTPRequestHandler):
    timeout = 5

    def do_POST(self):
        if self.path not in ("/citiri","/predictii"):
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= 16384:
                raise ValueError("Lungime invalidă.")
            p=json.loads(self.rfile.read(n))
            if self.path=="/citiri":
                salveaza(self.server.db,p)
            else:
                salveaza_predictie(self.server.db,p)
        except (ValueError, TypeError, KeyError, OverflowError, sqlite3.IntegrityError):
            return self.send_error(400)
        except sqlite3.Error:
            return self.send_error(500)
        self.send_response(201)
        self.end_headers()

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    with HTTPServer((IP, PORT_BACKEND), Receptor) as server, closing(sqlite3.connect(sys.argv[1])) as db:
        db.execute("""CREATE TABLE citiri (
            senzor TEXT NOT NULL, nr INTEGER NOT NULL, timestamp TEXT NOT NULL,
            valoare REAL, unitate TEXT NOT NULL, stare TEXT NOT NULL,
            abatere REAL, drift INTEGER NOT NULL, sursa TEXT NOT NULL, PRIMARY KEY (senzor, nr)
        )""")
        db.execute("CREATE TABLE istoric_zilnic (data TEXT PRIMARY KEY, pachet TEXT NOT NULL)")
        db.execute("""CREATE TABLE predictii (
            data_cunoscuta TEXT NOT NULL, data_tinta TEXT PRIMARY KEY, et0_ai REAL NOT NULL,
            et0_regula REAL NOT NULL, model TEXT NOT NULL, sursa TEXT NOT NULL)""")
        server.db = db
        print(f"Backend HTTP: {IP}:{PORT_BACKEND}/citiri", flush=True)
        server.serve_forever()
