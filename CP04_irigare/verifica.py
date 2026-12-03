"""Compară înregistrările salvate cu rezultatul așteptat al testului."""
import argparse
from contextlib import closing
from pathlib import Path
import sqlite3

from date import DOSAR, UNITATI, ZI


def verifica(dosar, scenariu):
    cale = (dosar / f"{scenariu}.db").resolve().as_uri()
    with closing(sqlite3.connect(cale + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        randuri = db.execute("SELECT * FROM citiri ORDER BY senzor, nr").fetchall()

    if len(randuri) != 72:
        raise ValueError(f"{scenariu}: așteptam 72 de rânduri, am găsit {len(randuri)}.")
    for r in randuri:
        s, ora = r["senzor"], r["nr"] - 1
        sursa = ZI[ora]
        v = float(sursa[s])
        stare, drift = "OK", 0
        abatere = 0 if s == "et0" else None
        # Aceste ore sunt cunoscute de test, nu de detectoare.
        if scenariu == "anomalii":
            if s == "temperatura" and ora == 12:
                v, stare = 48.5, "SPIKE"
            if s == "ploaie" and ora == 16:
                v, stare = None, "LIPSA"
            if s == "et0" and ora >= 16:
                abatere = (ora - 15) * 2 / 100
                v = round(v + abatere, 2)
                drift = int(ora >= 20)

        asteptat = (s, ora + 1, sursa["timestamp"], v, UNITATI[s], stare, abatere, drift)
        if tuple(r) != asteptat:
            raise ValueError(f"{scenariu}, {s}, {ora:02d}:00: rezultat neașteptat {tuple(r)}")
    return randuri


def detalii(dosar):
    verifica(dosar, "normal")
    randuri = verifica(dosar, "anomalii")
    print(f"SQLite | {dosar.name}/anomalii.db")
    print("ET0 (mm) | abatere = primit - reper\n")
    print("Ora     Reper    Primit    Abatere    Drift")
    for r in randuri:
        if r["senzor"] != "et0" or r["nr"] < 16:
            continue
        ora = r["nr"] - 1
        reper = float(ZI[ora]["et0"])
        semnal = "DA" if r["drift"] else "-"
        print(f"{ora:02d}:00   {reper:.2f}     {r['valoare']:.2f}      {r['abatere']:+.2f}      {semnal}")
    print("\nOK: datele și alertele corespund în ambele teste.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("dosar", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        dosar = args.dosar
        if dosar is None:
            dosar = max((DOSAR / "rulari").glob("test-*"),
                        key=lambda p: p.stat().st_mtime_ns, default=None)
        if dosar is None:
            raise SystemExit("Rulează întâi python3 demo.py")
        detalii(dosar)
    except (OSError, ValueError, sqlite3.Error) as eroare:
        raise SystemExit(f"Verificare eșuată: {eroare}")
