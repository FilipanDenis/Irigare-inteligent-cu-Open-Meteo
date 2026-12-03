"""O rulare a acestui script reprezintă un singur senzor."""
import argparse
import json
import socket
import time

from date import IP, PORT_SENZORI, UNITATI, ZI


def trimite(senzor, scenariu):
    with socket.create_connection((IP, PORT_SENZORI), timeout=5) as conexiune:
        for ora, rand in enumerate(ZI):
            valoare = float(rand[senzor])
            if scenariu == "anomalii":
                if senzor == "ploaie" and ora == 16:
                    continue  # Mesajul chiar lipsește. Nu trimitem zero.
                if senzor == "temperatura" and ora == 12:
                    valoare += 20
                if senzor == "et0" and ora >= 16:
                    valoare = round(valoare + 0.02 * (ora - 15), 2)

            mesaj = {"senzor": senzor, "nr": ora + 1, "timestamp": rand["timestamp"],
                     "valoare": valoare, "unitate": UNITATI[senzor], "sursa": "sintetic"}
            conexiune.sendall((json.dumps(mesaj) + "\n").encode())
            print(f"{senzor} {ora:02d}:00 {valoare:.2f} {UNITATI[senzor]}")
            time.sleep(0.05)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("senzor", choices=UNITATI)
    parser.add_argument("scenariu", choices=["normal", "anomalii"])
    args = parser.parse_args()
    trimite(args.senzor, args.scenariu)
