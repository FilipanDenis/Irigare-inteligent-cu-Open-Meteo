"""Pornește lanțul complet și verifică fiecare citire stocată în SQLite."""
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
from date import DOSAR, UNITATI, ZI, SURSA

def asteapta(proces, jurnal, text, aparitii=1, timeout=15):
    limita = time.monotonic() + timeout
    while time.monotonic() < limita:
        continut = jurnal.read_text(encoding="utf-8", errors="replace")
        if continut.count(text) >= aparitii:
            return continut
        if proces.poll() is not None:
            break
        time.sleep(0.05)
    raise RuntimeError(f"Nu apare {text!r} în {jurnal}:\n{continut}")

def ruleaza():
    radacina = DOSAR / "rulari"
    radacina.mkdir(exist_ok=True)
    dosar = Path(tempfile.mkdtemp(prefix="open-meteo-", dir=radacina))
    db = dosar / "citiri.db"
    procese = []
    def porneste(nume, *args):
        jurnal = dosar / f"{nume}.log"
        with jurnal.open("w", encoding="utf-8") as f:
            proces = subprocess.Popen([sys.executable, "-X", "utf8", "-u", *args], cwd=DOSAR, stdout=f, stderr=subprocess.STDOUT)
        procese.append(proces)
        return proces, jurnal
    try:
        b, lb = porneste("backend", "backend.py", str(db))
        asteapta(b, lb, "Backend HTTP:")
        g, lg = porneste("gateway", "gateway.py")
        asteapta(g, lg, "Gateway TCP:")
        clienti = [(s, *porneste(s, "senzor.py", s)) for s in UNITATI]
        trimise = 0
        for s, p, log in clienti:
            if p.wait(timeout=20) != 0:
                raise RuntimeError(log.read_text(encoding="utf-8"))
            trimise += log.read_text(encoding="utf-8").count("[SENZOR]")
        edge = asteapta(g, lg, "Conexiune încheiată.", len(clienti))
        cloud = lb.read_text(encoding="utf-8")
        confirmate = edge.count("HTTP 201")
        if trimise != 72 or confirmate != 72 or cloud.count("[CLOUD] Salvat") != 72:
            raise RuntimeError("Numărul de citiri trimise/confirmate/stocate nu este 72.")
    finally:
        for p in reversed(procese):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()
    with sqlite3.connect(db) as con:
        randuri = con.execute("SELECT senzor,nr,timestamp,valoare,unitate,stare,sursa FROM citiri ORDER BY senzor,nr").fetchall()
    asteptate = {(s,i): (r["timestamp"],float(r[s]),UNITATI[s],SURSA)
                 for s in UNITATI for i,r in enumerate(ZI,1)}
    assert len(randuri) == len(asteptate) == 72
    for s,n,t,v,u,st,src in randuri:
        assert (t,v,u,src) == asteptate.pop((s,n)), (s,n,t,v,u,src)
    assert not asteptate
    # Publicăm calea către ultima rulare verificată, fără a suprascrie bazele vechi.
    (radacina / "ultima.txt").write_text(str(db.relative_to(DOSAR)), encoding="utf-8")
    print("CP05 | Baia Mare |", ZI[0]["timestamp"][:10], "| Open-Meteo")
    print("Senzori:", trimise, "| Confirmări HTTP 201:", confirmate, "| Rânduri SQLite:", len(randuri))
    print("OK: 72/72 valori, timestamp-uri, unități și surse identice cu CSV.")
    for s in UNITATI:
        r = ZI[13]
        print(f"13:00 | {s:11} | {float(r[s]):.2f} {UNITATI[s]}")
    print("Alerte edge:", edge.count("[EDGE] LIPSA") + edge.count("[EDGE] SPIKE"))
    print("Alerte drift (referință replay):", cloud.count("[CLOUD] DRIFT"))
    print("Baza de date:", db.relative_to(DOSAR))
    print("Dashboard: python -m streamlit run dashboard.py")

if __name__ == "__main__":
    ruleaza()
