"""Rulează cele două scenarii, fiecare cu trei senzori, gateway și backend."""
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time

from date import DOSAR, UNITATI
from verifica import verifica


def asteapta(proces, jurnal, text, aparitii=1):
    limita = time.monotonic() + 10
    while time.monotonic() < limita:
        continut = jurnal.read_text(encoding="utf-8", errors="replace")
        if continut.count(text) >= aparitii:
            return continut
        if proces.poll() is not None:
            break
        time.sleep(0.05)
    raise RuntimeError(f"Nu am găsit '{text}' în {jurnal}.\n{continut}")


def ruleaza(dosar, scenariu):
    procese = []
    print(f"\nScenariu: {scenariu}")

    def porneste(nume, *argumente):
        jurnal = dosar / f"{scenariu}-{nume}.log"
        with jurnal.open("w", encoding="utf-8") as iesire:
            proces = subprocess.Popen([sys.executable, "-X", "utf8", "-u", *argumente],
                                      cwd=DOSAR, stdout=iesire, stderr=subprocess.STDOUT)
        procese.append(proces)
        return proces, jurnal

    try:
        backend, log_b = porneste("backend", "backend.py", str(dosar / f"{scenariu}.db"))
        asteapta(backend, log_b, "Backend HTTP:")
        gateway, log_g = porneste("gateway", "gateway.py")
        asteapta(gateway, log_g, "Gateway TCP:")
        clienti = [porneste(s, "senzor.py", s, scenariu) for s in UNITATI]
        trimise = 0
        for client, jurnal in clienti:
            if client.wait(timeout=20) != 0:
                raise RuntimeError(jurnal.read_text(encoding="utf-8"))
            trimise += len(jurnal.read_text(encoding="utf-8").splitlines())

        edge = asteapta(gateway, log_g, "Conexiune încheiată.", len(clienti))
        cloud = log_b.read_text(encoding="utf-8")
        alerte = [linie for linie in (edge + cloud).splitlines()
                  if linie.startswith(("[EDGE]", "[CLOUD]"))]
    finally:
        for proces in reversed(procese):
            if proces.poll() is None:
                proces.terminate()
                try:
                    proces.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    proces.kill()
                    proces.wait()

    # Citim bazele după oprirea serverelor.
    randuri = verifica(dosar, scenariu)
    if trimise != sum(r["valoare"] is not None for r in randuri):
        raise RuntimeError("Numărul valorilor stocate diferă de numărul mesajelor.")
    if len(alerte) != (3 if scenariu == "anomalii" else 0):
        raise RuntimeError("Număr neașteptat de alerte în jurnale.")
    print(f"Mesaje: {trimise} | Rânduri SQLite: {len(randuri)} | Alerte: {len(alerte)}")
    for linie in alerte:
        print(linie)


if __name__ == "__main__":
    try:
        radacina = DOSAR / "rulari"
        radacina.mkdir(exist_ok=True)
        dosar = Path(tempfile.mkdtemp(prefix="test-", dir=radacina))
        print(f"CP04 | 3 senzori | 24 de ore | {dosar.name}")
        for scenariu in ("normal", "anomalii"):
            ruleaza(dosar, scenariu)
        print("\nOK: ambele scenarii verificate în SQLite.")
    except (OSError, RuntimeError, ValueError, sqlite3.Error, subprocess.SubprocessError) as eroare:
        raise SystemExit(f"EROARE: {eroare}")
