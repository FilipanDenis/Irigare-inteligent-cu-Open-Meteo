"""Pornește lanțul complet și verifică fiecare citire stocată în SQLite."""
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
import json
from contract_ai import AI_DIR, ZI_CUNOSCUTA, ZI_TINTA, ET0, citeste_zile, predict_from_history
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
        zilnic,lz = porneste("senzor_zilnic", "senzor_zilnic.py")
        trimise = 0
        for s, p, log in clienti:
            if p.wait(timeout=20) != 0:
                raise RuntimeError(log.read_text(encoding="utf-8"))
            trimise += log.read_text(encoding="utf-8").count("[SENZOR]")
        if zilnic.wait(timeout=20)!=0:
            raise RuntimeError(lz.read_text(encoding="utf-8"))
        asteapta(g,lg,"Conexiune zilnică încheiată.")
        edge = asteapta(g, lg, "Conexiune încheiată.", len(clienti))
        cloud = lb.read_text(encoding="utf-8")
        confirmate = edge.count("[EDGE] HTTP 201")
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
        istorice=con.execute("SELECT data,pachet FROM istoric_zilnic ORDER BY data").fetchall()
        predictii=con.execute("SELECT data_cunoscuta,data_tinta,et0_ai,et0_regula,model FROM predictii").fetchall()
    assert len(istorice)==7 and len(predictii)==1
    assert max(x[0] for x in istorice)==str(ZI_CUNOSCUTA)
    zi_cunoscuta,zi_tinta,ai,base,model=predictii[0]
    assert (zi_cunoscuta,zi_tinta)==(str(ZI_CUNOSCUTA),str(ZI_TINTA))
    sursa=[r for r in citeste_zile(AI_DIR/"meteo_zilnice.json") if r["data"]<=ZI_CUNOSCUTA][-7:]
    assert abs(ai-predict_from_history(json.loads((AI_DIR/"model_et0.json").read_text()),sursa))<1e-8
    assert base==sursa[-1][ET0]
    asteptate = {(s,i): (r["timestamp"],float(r[s]),UNITATI[s],SURSA)
                 for s in UNITATI for i,r in enumerate(ZI,1)}
    assert len(randuri) == len(asteptate) == 72
    for s,n,t,v,u,st,src in randuri:
        assert (t,v,u,src) == asteptate.pop((s,n)), (s,n,t,v,u,src)
    assert not asteptate
    # Publicăm calea către ultima rulare verificată, fără a suprascrie bazele vechi.
    (radacina / "ultima.txt").write_text(str(db.relative_to(DOSAR)), encoding="utf-8")
    print("INTEGRARE AI | Baia Mare |", ZI[0]["timestamp"][:10], "| Open-Meteo")
    print("Senzori:", trimise, "| Confirmări HTTP 201:", confirmate, "| Rânduri SQLite:", len(randuri))
    print("OK: 72/72 valori, timestamp-uri, unități și surse identice cu CSV.")
    for s in UNITATI:
        r = ZI[13]
        print(f"13:00 | {s:11} | {float(r[s]):.2f} {UNITATI[s]}")
    print("Alerte edge:", edge.count("[EDGE] LIPSA") + edge.count("[EDGE] SPIKE"))
    print("Alerte drift (referință replay):", cloud.count("[CLOUD] DRIFT"))
    print("AI la edge | 7 zile primite prin TCP | model:",model)
    print(f"Ultima zi cunoscută {zi_cunoscuta} → predicție pentru {zi_tinta}: {ai:.3f} mm/zi")
    print(f"Regulă simplă: {base:.3f} mm/zi")
    print("OK: 7 istorice zilnice + 1 predicție în SQLite, trimise prin HTTP 201 de gateway.")
    print("Baza de date:", db.relative_to(DOSAR))
    print("Dashboard: python -m streamlit run dashboard_integrat.py")

if __name__ == "__main__":
    ruleaza()
