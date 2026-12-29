"""Edge: un fir de execuție pentru fiecare conexiune TCP."""
from http.client import HTTPConnection
import json
import math
from socketserver import StreamRequestHandler, ThreadingTCPServer

from date import IP, ORE, PORT_BACKEND, PORT_SENZORI, UNITATI, SURSA


def este_spike(a, b, c):
    # b se îndepărtează de ambii vecini, iar c revine aproape de a.
    if None in (a, b, c):
        return False
    return abs(b - a) > 8 and abs(b - c) > 8 and abs(c - a) <= 4


def ore_complete(flux):
    senzor = None
    asteptat = 1
    for linie in flux:
        p = json.loads(linie)
        if senzor is None:
            senzor = p["senzor"]
        nr, valoare = p["nr"], p["valoare"]
        if (p["senzor"] != senzor or p["unitate"] != UNITATI[senzor]
                or p["sursa"] != SURSA or type(nr) is not int
                or not asteptat <= nr <= len(ORE) or p["timestamp"] != ORE[nr - 1]
                or type(valoare) not in (int, float) or not math.isfinite(valoare)):
            raise ValueError("Pachet invalid, duplicat sau în afara ordinii.")
        for lipsa in range(asteptat, nr):
            yield senzor, lipsa, None
        yield senzor, nr, valoare
        asteptat = nr + 1

    # În acest demo, închiderea conexiunii înseamnă sfârșitul zilei.
    if senzor is not None:
        for lipsa in range(asteptat, len(ORE) + 1):
            yield senzor, lipsa, None


def transmite(senzor, nr, valoare, spike=False):
    stare = "LIPSA" if valoare is None else ("SPIKE" if spike else "OK")
    moment = ORE[nr - 1]
    p = {"senzor": senzor, "nr": nr, "timestamp": moment, "valoare": valoare,
         "unitate": UNITATI[senzor], "stare": stare, "sursa": SURSA}
    http = HTTPConnection(IP, PORT_BACKEND, timeout=5)
    try:
        http.request("POST", "/citiri", json.dumps(p), {"Content-Type": "application/json"})
        raspuns = http.getresponse()
        if raspuns.status != 201:
            raise RuntimeError(f"Salvare eșuată: HTTP {raspuns.status}")
        raspuns.read()
    finally:
        http.close()
    print(f"[EDGE] HTTP 201 | {senzor:11} | {moment} | {valoare} {UNITATI[senzor]}", flush=True)
    if stare != "OK":
        detaliu = "NULL" if valoare is None else f"{valoare:.1f} °C"
        print(f"[EDGE] {stare:5} | {senzor:11} | {moment[11:16]} | {detaliu}")


class Senzor(StreamRequestHandler):
    def handle(self):
        a = b = None
        for senzor, nr, c in ore_complete(self.rfile):
            if senzor != "temperatura":
                transmite(senzor, nr, c)
            else:
                # Păstrăm temperatura b până ajunge ora următoare, c.
                if nr > 1:
                    transmite(senzor, nr - 1, b, este_spike(a, b, c))
                a, b = b, c
                if nr == len(ORE):
                    transmite(senzor, nr, c)
        print("Conexiune încheiată.", flush=True)


if __name__ == "__main__":
    ThreadingTCPServer.allow_reuse_address = True
    with ThreadingTCPServer((IP, PORT_SENZORI), Senzor) as server:
        print(f"Gateway TCP: {IP}:{PORT_SENZORI}", flush=True)
        server.serve_forever()
