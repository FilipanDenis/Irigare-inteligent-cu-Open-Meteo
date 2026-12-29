"""Descarcă și validează o zi istorică din Open-Meteo; salvează JSON și CSV."""
import argparse
import csv
from datetime import date, datetime, timedelta
import json
import math
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

DOSAR = Path(__file__).resolve().parent
MAP = {"temperatura": "temperature_2m", "ploaie": "precipitation", "et0": "et0_fao_evapotranspiration"}
TZ = "Europe/Bucharest"
LAT, LON = 47.65, 23.58

def descarca(zi, local=None):
    url = "https://archive-api.open-meteo.com/v1/archive?" + urlencode({
        "latitude": LAT, "longitude": LON, "start_date": zi, "end_date": zi,
        "hourly": ",".join(MAP.values()), "timezone": TZ})
    if local:
        raw = Path(local).read_bytes()
    else:
        with urlopen(url, timeout=30) as raspuns:
            raw = raspuns.read()
    datele = json.loads(raw)
    if datele.get("timezone") != TZ:
        raise ValueError("Fus orar neașteptat.")
    orar = datele["hourly"]
    asteptat = [(datetime.fromisoformat(zi) + timedelta(hours=i)).isoformat(timespec="minutes") for i in range(24)]
    if orar["time"] != asteptat:
        raise ValueError("Ziua nu conține exact cele 24 de ore solicitate.")
    randuri = []
    for i, t in enumerate(asteptat):
        rand = {"timestamp": t}
        for senzor, camp in MAP.items():
            val = orar[camp][i]
            if type(val) not in (int,float) or not math.isfinite(val):
                raise ValueError(f"Citire lipsă sau invalidă: {camp} la {t}")
            if senzor in ("ploaie","et0") and val < 0:
                raise ValueError(f"Citire negativă: {camp}")
            rand[senzor] = val
        randuri.append(rand)
    (DOSAR / "open_meteo_original.json").write_bytes(raw)
    with (DOSAR / "date_open_meteo.csv").open("w", newline="", encoding="utf-8") as f:
        csvout = csv.DictWriter(f, fieldnames=["timestamp", *MAP])
        csvout.writeheader()
        csvout.writerows(randuri)
    (DOSAR / "sursa.txt").write_text(url + "\nFus orar: " + TZ + "\nDate istorice modelate, Open-Meteo, CC BY 4.0.\n", encoding="utf-8")
    print(f"Open-Meteo | Baia Mare | {zi} | {TZ}")
    print(f"Salvat: 24 ore × 3 variabile = 72 citiri.")
    print("Sursa:", url)
    print("CSV: date_open_meteo.csv")
    print("Exemplu 13:00:", randuri[13])

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--zi", default="2026-07-01", type=date.fromisoformat)
    p.add_argument("--json", help="Folosește un JSON arhivat, fără o nouă cerere HTTP.")
    a = p.parse_args()
    descarca(a.zi.isoformat() if isinstance(a.zi,date) else a.zi, a.json)
