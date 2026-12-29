"""Contract comun pentru pachetele de șapte zile și predicție."""
from datetime import date,timedelta
from pathlib import Path
import math
import os
import sys
from date import DOSAR, ORE, SURSA

AI_DIR=Path(os.environ.get("AI_ET0_DIR",DOSAR.parent/"AI_ET0")).resolve()
sys.path.insert(0,str(AI_DIR))
from edge_ai import CAMPURI, ET0, citeste_zile, predict_from_history

ZI_CUNOSCUTA=date.fromisoformat(ORE[0][:10])
ZI_TINTA=ZI_CUNOSCUTA+timedelta(days=1)

def valideaza_istoric(pachete):
    if len(pachete)!=7:
        raise ValueError("Sunt necesare exact 7 zile complete.")
    istoric=[]
    for i,p in enumerate(pachete):
        asteptata=ZI_CUNOSCUTA-timedelta(days=6-i)
        if p.get("tip")!="meteo_zilnic" or p.get("sursa")!=SURSA or p.get("data")!=asteptata.isoformat():
            raise ValueError("Sursa, tipul sau data este invalidă.")
        val={}
        for k in CAMPURI:
            v=p[k]
            if type(v) not in (int,float) or not math.isfinite(v):
                raise ValueError("Valoare meteo invalidă.")
            val[k]=float(v)
        if not (0 <= val["relative_humidity_2m_mean"] <=100
                and all(val[k]>=0 for k in CAMPURI[3:])):
            raise ValueError("Date în afara domeniului fizic.")
        istoric.append({"data":asteptata,**val})
    return istoric
