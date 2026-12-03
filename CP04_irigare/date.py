"""Ziua de referință din CP03 și adresele locale ale simulării."""
import csv
from datetime import datetime, timedelta
from pathlib import Path

IP = "127.0.0.1"
PORT_SENZORI = 5054
PORT_BACKEND = 8304
UNITATI = {"temperatura": "C", "ploaie": "mm", "et0": "mm"}
DOSAR = Path(__file__).resolve().parent

with (DOSAR / "date_sintetice.csv").open(encoding="utf-8") as fisier:
    ZI = list(csv.DictReader(fisier))

ORE = [rand["timestamp"] for rand in ZI]
momente = [datetime.fromisoformat(ora) for ora in ORE]
if (len(ORE) != 24 or momente[0].time().isoformat() != "00:00:00" or
        any(b - a != timedelta(hours=1) for a, b in zip(momente, momente[1:]))):
    raise ValueError("Sursa trebuie să conțină 24 de ore consecutive de la miezul nopții.")
