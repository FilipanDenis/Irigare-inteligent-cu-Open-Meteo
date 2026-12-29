"""Experiment retrospectiv, două metode pe aceleași date reale."""
import csv
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path
import json
import math
from model_sol import Config, simuleaza

DOSAR = Path(__file__).resolve().parent
CFG = Config()  # Identic cu etapa de simulare.
ORA_FIXA = "06:00"

def citeste_arhiva(cale, luna):
    d=json.loads(cale.read_text(encoding="utf-8"))
    h=d["hourly"]
    zile=30 if luna==6 else 31
    start=datetime(2026,luna,1)
    asteptate=[(start+timedelta(hours=i)).isoformat(timespec="minutes") for i in range(zile*24)]
    if h["time"] != asteptate or d["timezone"]!="Europe/Bucharest":
        raise ValueError("Arhivă incompletă sau fus orar greșit.")
    units=d["hourly_units"]
    if units["precipitation"]!="mm" or units["et0_fao_evapotranspiration"]!="mm":
        raise ValueError("Unități meteo neașteptate.")
    p,e=h["precipitation"],h["et0_fao_evapotranspiration"]
    if not len(p)==len(e)==len(asteptate):
        raise ValueError("Seriile au lungimi diferite.")
    if any(type(x) not in (int,float) or not math.isfinite(x) or x<0 for x in p+e):
        raise ValueError("Date lipsă sau invalide. Nu le completăm cu zero.")
    return list(zip(asteptate,p,e))

def fixa(doza):
    # La aceeași oră se administrează aceeași doză, indiferent de vreme.
    return lambda moment, rezerva, cfg: doza if moment[11:16]==ORA_FIXA else 0.0

def metrici(randuri, cfg):
    deficit_zile={r["timestamp"][:10] for r in randuri if r["deficit_mm"]>1e-8}
    prag_zile={r["timestamp"][:10] for r in randuri if r["rezerva_inainte_pompa_mm"]<cfg.prag-1e-8}
    zile=len({r["timestamp"][:10] for r in randuri})
    return {
        "zile": zile,
        "apa_l": sum(r["irigare_l"] for r in randuri),
        "porniri": sum(r["irigare_l"]>0 for r in randuri),
        "deficit_zile": len(deficit_zile),
        "deficit_pct": 100*len(deficit_zile)/zile,
        "deficit_mm": sum(r["deficit_mm"] for r in randuri),
        "sub_prag_zile": len(prag_zile),
        "drenaj_mm": sum(r["drenaj_mm"] for r in randuri),
        "rezerva_finala_mm": randuri[-1]["rezerva_finala_mm"],
        "rezerva_minima_mm": min(r["rezerva_inainte_pompa_mm"] for r in randuri),
    }

def calibreaza(meteo, cfg):
    # Căutăm doza minimă în pași de 0,1 mm, doar pe luna IUNIE.
    # Cerințe: zero zile cu deficit ET și rezervă finală >= rezerva de pornire.
    for i in range(math.ceil(cfg.capacitate*10)+1):
        doza=i/10
        rezultate=simuleaza(meteo,cfg,fixa(doza))
        m=metrici(rezultate,cfg)
        if m["deficit_zile"]==0 and m["rezerva_finala_mm"]>=cfg.initial-1e-8:
            return doza,m
    raise RuntimeError("Nicio doză din intervalul de calibrare nu îndeplinește criteriile.")

def zilnic(randuri, metode):
    iesire=[]
    for metoda, rows in zip(metode,randuri):
        grupe=defaultdict(list)
        for r in rows:
            grupe[r["timestamp"][:10]].append(r)
        cumul=0
        for zi,rr in sorted(grupe.items()):
            apa=sum(r["irigare_l"] for r in rr); cumul+=apa
            iesire.append({
                "zi":zi,"metoda":metoda,"ploaie_mm":sum(r["ploaie_mm"] for r in rr),
                "et0_mm":sum(r["et0_mm"] for r in rr),"apa_l":apa,"apa_cumulata_l":cumul,
                "rezerva_mm":rr[-1]["rezerva_finala_mm"],"deficit_mm":sum(r["deficit_mm"] for r in rr),
                "drenaj_mm":sum(r["drenaj_mm"] for r in rr)
            })
    return iesire

def evalueaza():
    iunie=citeste_arhiva(DOSAR/"date"/"iunie.json",6)
    iulie=citeste_arhiva(DOSAR/"date"/"iulie.json",7)
    doza,m_cal=calibreaza(iunie,CFG)
    # Ambele metode pornesc din aceeași stare la 1 iulie, fără resetare zilnică.
    r_fix=simuleaza(iulie,CFG,fixa(doza))
    r_adapt=simuleaza(iulie,CFG)
    f,a=metrici(r_fix,CFG),metrici(r_adapt,CFG)
    economie=100*(f["apa_l"]-a["apa_l"])/f["apa_l"] if f["apa_l"] else None
    diferenta=a["deficit_pct"]-f["deficit_pct"]
    ipoteza=economie is not None and economie>=10 and diferenta<=1
    # Verificăm bilanțul lunar al fiecărei metode.
    for rows in (r_fix,r_adapt):
        lhs=CFG.initial+sum(r["ploaie_mm"]+r["irigare_mm"] for r in rows)
        rhs=rows[-1]["rezerva_finala_mm"]+sum(r["pierdere_mm"]+r["drenaj_mm"] for r in rows)
        if abs(lhs-rhs)>1e-7:
            raise RuntimeError("Bilanț lunar inconsistent.")
    return {"doza_mm":doza,"calibrare":m_cal,"fix":f,"adaptiv":a,
            "economie_pct":economie,"diferenta_deficit_pp":diferenta,
            "ipoteza":ipoteza,"ploaie_mm":sum(p for _,p,e in iulie),
            "et0_mm":sum(e for _,p,e in iulie),"zilnic":zilnic([r_fix,r_adapt],["Program fix","Adaptiv"]),
            "orar":[{"metoda":m,**r} for m,rs in (("Program fix",r_fix),("Adaptiv",r_adapt)) for r in rs]}

def exporta(rows,cale):
    with cale.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
        for r in rows: w.writerow({k:round(v,5) if isinstance(v,float) else v for k,v in r.items()})

if __name__=="__main__":
    r=evalueaza()
    print("COMPARAȚIE | Baia Mare | iulie 2026 | 31 de zile, 744 ore")
    print(f"Calibrare IUNIE 2026 | doză fixă {r['doza_mm']:.1f} mm/zi la {ORA_FIXA}")
    print(f"Ploaie: {r['ploaie_mm']:.2f} mm | ET₀: {r['et0_mm']:.2f} mm")
    print(f"{'Indicator':26s} {'Program fix':>14} {'Adaptiv':>14}")
    print("-"*57)
    for k,nume in [("apa_l","Apă administrată (L)"),("porniri","Porniri pompă"),("deficit_zile","Zile cu deficit ET"),("deficit_pct","Zile cu deficit (%)"),("deficit_mm","Deficit ET total (mm)"),("sub_prag_zile","Zile sub prag"),("drenaj_mm","Drenaj (mm)"),("rezerva_finala_mm","Rezervă finală (mm)")]:
        print(f"{nume:26s} {r['fix'][k]:14.2f} {r['adaptiv'][k]:14.2f}")
    print("-"*57)
    print(f"Economie apă: {r['economie_pct']:.2f}%" if r['economie_pct'] is not None else "Economie procentuală nedefinită")
    print(f"Schimbare deficit: {r['diferenta_deficit_pp']:+.2f} puncte procentuale")
    print("Ipoteza 10% / +1 pp:", "SUSȚINUTĂ în acest experiment" if r["ipoteza"] else "NESUSȚINUTĂ în acest experiment")
    print("Rezultatul se referă la simulare, nu la măsurători ale unui sol real.")
    exporta(r["zilnic"],DOSAR/"rezultate_zilnice.csv")
    exporta(r["orar"],DOSAR/"rezultate_orare.csv")
    print("Salvat: rezultate_zilnice.csv, rezultate_orare.csv")
