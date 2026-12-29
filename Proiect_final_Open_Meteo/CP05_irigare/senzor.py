"""Un proces simulează un senzor care redă datele orare istorice."""
import argparse
import json
import socket
import time
from date import IP, PORT_SENZORI, UNITATI, ZI, SURSA

def trimite(senzor):
    with socket.create_connection((IP, PORT_SENZORI), timeout=5) as conexiune:
        for i, rand in enumerate(ZI, start=1):
            valoare = float(rand[senzor])
            mesaj = {"senzor": senzor, "nr": i, "timestamp": rand["timestamp"],
                     "valoare": valoare, "unitate": UNITATI[senzor], "sursa": SURSA}
            conexiune.sendall((json.dumps(mesaj) + "\n").encode())
            print(f"[SENZOR] {senzor:11} | {rand['timestamp']} | {valoare:.2f} {UNITATI[senzor]}", flush=True)
            time.sleep(0.05)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("senzor", choices=UNITATI)
    trimite(p.parse_args().senzor)
