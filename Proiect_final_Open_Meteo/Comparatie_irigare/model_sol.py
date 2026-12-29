"""Simularea unui sol și a unei pompe virtuale, cu datele SQLite din CP05."""
import argparse
import csv
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
import math
import sqlite3

DOSAR = Path(__file__).resolve().parent

@dataclass(frozen=True)
class Config:
    suprafata: float = 1.0       # m²
    capacitate: float = 20.0    # mm de apă disponibilă
    initial: float = 12.0      # mm
    prag: float = 8.0          # mm
    tinta: float = 15.0        # mm
    debit: float = 2.0         # L/min
    kc: float = 1.0            # coeficient de cultură ales pentru demo

    def __post_init__(self):
        if not all(math.isfinite(v) for v in vars(self).values()):
            raise ValueError("Parametrii trebuie să fie numere finite.")
        if not (0 <= self.prag < self.tinta <= self.capacitate
                and 0 <= self.initial <= self.capacitate
                and self.suprafata > 0 and self.debit > 0 and self.kc >= 0):
            raise ValueError("Verifică pragul, ținta, capacitatea, rezerva inițială și debitul.")

def citeste_meteo(db):
    """Citim numai din SQLite, fără a modifica baza CP05."""
    if not db.is_file():
        raise FileNotFoundError(f"Nu găsesc baza: {db}")
    with sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True) as con:
        randuri = con.execute(
            "SELECT timestamp,senzor,valoare,stare,unitate FROM citiri "
            "WHERE senzor IN ('ploaie','et0') ORDER BY timestamp,senzor"
        ).fetchall()
    serii = {}
    for moment, senzor, valoare, stare, unitate in randuri:
        if (stare != "OK" or valoare is None or not math.isfinite(valoare)
                or valoare < 0 or unitate != "mm"):
            raise ValueError(f"Citire invalidă la {moment}, {senzor}. Nu o transformăm în zero.")
        valori = serii.setdefault(moment,{})
        if senzor in valori:
            raise ValueError(f"Citire duplicată: {moment} {senzor}")
        valori[senzor] = valoare
    ore = sorted(serii)
    if len(ore) != 24 or any(set(serii[t]) != {"ploaie","et0"} for t in ore):
        raise ValueError("Avem nevoie de 24 de ore complete cu ploaie și ET₀.")
    momente = [datetime.fromisoformat(t) for t in ore]
    if (momente[0].hour != 0 or momente[0].minute != 0 or
            any(b-a != timedelta(hours=1) for a,b in zip(momente,momente[1:]))):
        raise ValueError("Orele nu sunt consecutive.")
    return [(t, serii[t]["ploaie"], serii[t]["et0"]) for t in ore]

def simuleaza(meteo, cfg, comanda=None):
    """Bilanț orar al unui rezervor de sol; nu folosește prognoza viitoare."""
    rezerva = cfg.initial
    rezultate = []
    for moment, ploaie, et0 in meteo:
        if not (math.isfinite(ploaie) and math.isfinite(et0) and ploaie >= 0 and et0 >= 0):
            raise ValueError("Date meteo invalide.")
        inceput = rezerva
        # 1. Precipitațiile intră în sol; excesul se scurge.
        drenaj = max(0.0, inceput + ploaie - cfg.capacitate)
        dupa_ploaie = min(cfg.capacitate, inceput + ploaie)
        # 2. Apa pierdută prin ET = ET₀ × Kc, limitată la rezerva disponibilă.
        necesar = et0 * cfg.kc
        pierdere = min(dupa_ploaie, necesar)
        deficit = max(0.0, necesar - pierdere)
        inainte_pompa = dupa_ploaie - pierdere
        # 3. Pompă virtuală: dacă rezerva a coborât sub prag (sau la prag),
        #    comandăm un impuls de udare până la țintă.
        if comanda is None:
            apa_mm = cfg.tinta - inainte_pompa if inainte_pompa <= cfg.prag else 0.0
        else:
            apa_mm = float(comanda(moment, inainte_pompa, cfg))
        if not math.isfinite(apa_mm) or apa_mm < 0:
            raise ValueError("Doză invalidă.")
        # Udarea fixă poate depăși capacitatea și produce drenaj suplimentar.
        drenaj += max(0.0, inainte_pompa + apa_mm - cfg.capacitate)
        rezerva = min(cfg.capacitate, inainte_pompa + apa_mm)
        litri = apa_mm * cfg.suprafata  # 1 mm pe 1 m² = 1 litru
        durata_min = litri / cfg.debit
        eroare = inceput + ploaie + apa_mm - pierdere - drenaj - rezerva
        if abs(eroare) > 1e-8 or not 0 <= rezerva <= cfg.capacitate:
            raise RuntimeError("Bilanț de apă incorect.")
        rezultate.append({
            "timestamp": moment, "rezerva_initiala_mm": inceput,
            "ploaie_mm": ploaie, "et0_mm": et0, "et_potentiala_mm": necesar,
            "pierdere_mm": pierdere, "deficit_mm": deficit, "drenaj_mm": drenaj,
            "rezerva_inainte_pompa_mm": inainte_pompa, "irigare_mm": apa_mm,
            "irigare_l": litri, "durata_pompa_min": durata_min,
            "comanda_pompa": "PORNIRE" if apa_mm > 0 else "OPRITA",
            "rezerva_finala_mm": rezerva,
        })
    return rezultate

def salveaza(randuri, cale):
    with cale.open("w",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f, fieldnames=list(randuri[0]))
        writer.writeheader()
        for r in randuri:
            writer.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in r.items()})

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cp05",type=Path,default=DOSAR.parent/"CP05_irigare")
    p.add_argument("--db",type=Path,help="Baza SQLite, dacă nu folosești ultima rulare CP05.")
    p.add_argument("--suprafata",type=float,default=1)
    p.add_argument("--capacitate",type=float,default=20)
    p.add_argument("--initial",type=float,default=12)
    p.add_argument("--prag",type=float,default=8)
    p.add_argument("--tinta",type=float,default=15)
    p.add_argument("--debit",type=float,default=2)
    p.add_argument("--kc",type=float,default=1)
    a=p.parse_args()
    cfg=Config(a.suprafata,a.capacitate,a.initial,a.prag,a.tinta,a.debit,a.kc)
    db=a.db if a.db else a.cp05 / (a.cp05/"rulari"/"ultima.txt").read_text(encoding="utf-8").strip()
    randuri=simuleaza(citeste_meteo(db),cfg)
    print("SIMULARE IRIGARE |",randuri[0]["timestamp"][:10])
    print(f"Suprafață {cfg.suprafata:g} m² | inițial {cfg.initial:g} mm | prag {cfg.prag:g} mm | țintă {cfg.tinta:g} mm")
    print("Ora    Ploaie     ET₀   Rezervă înainte  Pompă     Apă (L)   Rezervă după")
    print("-"*76)
    for r in randuri:
        print(f"{r['timestamp'][11:16]}  {r['ploaie_mm']:6.2f}  {r['et0_mm']:6.2f}  {r['rezerva_inainte_pompa_mm']:15.2f}  {r['comanda_pompa']:8}  {r['irigare_l']:8.2f}  {r['rezerva_finala_mm']:12.2f}")
        if r["irigare_l"] > 0:
            print(f"       → impuls virtual de {r['durata_pompa_min']:.2f} min; apoi pompa se oprește.")
    print("-"*76)
    total=lambda k: sum(r[k] for r in randuri)
    print(f"Ploaie totală: {total('ploaie_mm'):.2f} mm | ET₀ total: {total('et0_mm'):.2f} mm")
    print(f"Udare totală: {total('irigare_l'):.2f} L | Porniri pompă: {sum(r['irigare_l']>0 for r in randuri)}")
    print(f"Rezerva finală: {randuri[-1]['rezerva_finala_mm']:.2f} mm | Deficit: {total('deficit_mm'):.2f} mm")
    cale=DOSAR/"simulare.csv"
    salveaza(randuri,cale)
    print("Salvat:",cale.name)

if __name__=="__main__":
    try:
        main()
    except (OSError,ValueError,sqlite3.Error) as e:
        raise SystemExit(f"EROARE: {e}")
