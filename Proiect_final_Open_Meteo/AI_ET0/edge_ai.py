"""Funcții pure Python pentru predicția ET₀ de mâine. Fără scikit-learn la inferență."""
from datetime import date,timedelta
from pathlib import Path
import math
import json
import argparse
import struct

DOSAR = Path(__file__).resolve().parent
CAMPURI = ["temperature_2m_max","temperature_2m_min","relative_humidity_2m_mean",
           "wind_speed_10m_max","shortwave_radiation_sum","precipitation_sum",
           "et0_fao_evapotranspiration"]
ET0 = CAMPURI[-1]
FEATURES = ["tmax_azi","tmin_azi","umiditate_azi","vant_max_azi","radiatie_azi","ploaie_azi",
            "et0_azi","et0_ieri","et0_medie_3z","et0_medie_7z","sin_sezon","cos_sezon"]

def citeste_zile(cale):
    obj=json.loads(Path(cale).read_text(encoding="utf-8"))
    d=obj["daily"]; n=len(d["time"])
    if obj["timezone"]!="Europe/Bucharest" or n<7:
        raise ValueError("Arhivă invalidă.")
    if any(len(d[k])!=n for k in CAMPURI):
        raise ValueError("Lungimi diferite.")
    rows=[]
    for i,t in enumerate(d["time"]):
        day=date.fromisoformat(t)
        if rows and day!=rows[-1]["data"]+timedelta(days=1):
            raise ValueError("Zile lipsă sau duplicate.")
        r={"data":day}
        for k in CAMPURI:
            val=d[k][i]
            if type(val) not in (int,float) or not math.isfinite(val):
                raise ValueError(f"Valoare lipsă/invalidă: {k} {t}")
            r[k]=float(val)
        rows.append(r)
    return rows

def caracteristici(istoric):
    """La sfârșitul zilei D, doar zilele D-6…D sunt cunoscute."""
    if len(istoric)<7:
        raise ValueError("Sunt necesare minimum șapte zile complete.")
    ultimele=istoric[-7:]
    if any(b["data"]!=a["data"]+timedelta(days=1) for a,b in zip(ultimele,ultimele[1:])):
        raise ValueError("Cele șapte zile trebuie să fie consecutive.")
    azi=ultimele[-1]
    maine=azi["data"]+timedelta(days=1)
    unghi=2*math.pi*(maine.timetuple().tm_yday-1)/365.25
    x=[azi[k] for k in CAMPURI]+[ultimele[-2][ET0],
        sum(r[ET0] for r in ultimele[-3:])/3,
        sum(r[ET0] for r in ultimele)/7,
        math.sin(unghi),math.cos(unghi)]
    if not all(math.isfinite(v) for v in x):
        raise ValueError("Caracteristici invalide.")
    return x

def prezice(model,x):
    if model["features"]!=FEATURES or len(x)!=len(FEATURES):
        raise ValueError("Intrările nu corespund modelului.")
    if model["tip"]=="ridge":
        val=model["intercept"]+sum(c*((v-m)/s) for c,v,m,s in zip(model["coef"],x,model["mean"],model["scale"]))
    elif model["tip"]=="random_forest":
        # Scikit-learn folosește float32 pentru intrările arborilor.
        x=[struct.unpack("f",struct.pack("f",v))[0] for v in x]
        rez=[]
        for t in model["arbori"]:
            i=0
            while t["left"][i]!=-1:
                f=t["feature"][i]
                i=t["left"][i] if x[f]<=t["threshold"][i] else t["right"][i]
            rez.append(t["value"][i])
        val=sum(rez)/len(rez)
    else:
        raise ValueError("Tip de model necunoscut.")
    return max(0.0,val)

def predict_from_history(model,istoric):
    return prezice(model,caracteristici(istoric))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--zi",default="2026-07-30",help="Ziua D, completă; prognozăm D+1.")
    p.add_argument("--arhiva",type=Path,default=DOSAR/"meteo_zilnice.json")
    p.add_argument("--model",type=Path,default=DOSAR/"model_et0.json")
    a=p.parse_args()
    zile=citeste_zile(a.arhiva)
    d=date.fromisoformat(a.zi)
    istoric=[r for r in zile if r["data"]<=d]
    if not istoric or istoric[-1]["data"]!=d:
        raise SystemExit("Data nu există în arhivă.")
    model=json.loads(a.model.read_text(encoding="utf-8"))
    pred=predict_from_history(model,istoric)
    maine=d+timedelta(days=1)
    print("EDGE AI |",model["nume"])
    print("Ultima zi cunoscută:",d)
    print("Prezic ET0 pentru:",maine)
    print(f"Predicție AI: {pred:.3f} mm/zi")
    print(f"Regula simplă (ET0 azi): {istoric[-1][ET0]:.3f} mm/zi")
    real=next((x[ET0] for x in zile if x["data"]==maine),None)
    if real is not None:
        print(f"Reper istoric (doar pentru verificare): {real:.3f} mm/zi")
        print(f"Eroare absolută AI: {abs(pred-real):.3f} mm")
