"""Frontend final pentru datele orare, pompa simulată și predicția AI de la gateway."""
from contextlib import closing
from pathlib import Path
import sqlite3
import sys
import json

import altair as alt
import pandas as pd
import streamlit as st

DOSAR=Path(__file__).resolve().parent
sys.path.insert(0,str(DOSAR.parent/"Simulare_irigare"))
from simulare import Config, citeste_meteo, simuleaza

st.title("🌱 Irigare inteligentă cu Edge AI")
st.caption("Date istorice Open-Meteo · Baia Mare · Simulare IoT locală")
st.markdown("**Senzori orari + istoric zilnic → Gateway (AI la edge) → Backend (HTTP) → SQLite → Dashboard**")
st.sidebar.header("Rulări")
dbs=sorted((DOSAR/"rulari").glob("*/citiri.db"),key=lambda p:p.stat().st_mtime,reverse=True)
valid=[]
for p in dbs:
    try:
        with closing(sqlite3.connect(f"{p.resolve().as_uri()}?mode=ro",uri=True)) as con:
            if con.execute("SELECT COUNT(*) FROM citiri").fetchone()[0]==72 and con.execute("SELECT COUNT(*) FROM predictii").fetchone()[0]==1:
                valid.append(p)
    except sqlite3.Error:
        pass
if not valid:
    st.error("Rulează mai întâi python3 demo_ai.py.")
    st.stop()
db=st.sidebar.selectbox("Baza SQLite",valid,format_func=lambda p:p.parent.name)
with closing(sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro",uri=True)) as con:
    date=pd.read_sql_query("SELECT * FROM citiri ORDER BY timestamp,senzor",con)
    istoric=pd.read_sql_query("SELECT * FROM istoric_zilnic ORDER BY data",con)
    p=pd.read_sql_query("SELECT * FROM predictii",con).iloc[0]
cfg=Config()
rows=pd.DataFrame(simuleaza(citeste_meteo(db),cfg))
rows["ora"]=rows["timestamp"].str[11:16]
meteo=date.pivot(index="timestamp",columns="senzor",values="valoare").reset_index()
meteo["ora"]=meteo["timestamp"].str[11:16]
ore=list(rows["ora"])
x=alt.X("ora:O",title="Ora locală",sort=ore,axis=alt.Axis(labelAngle=0,labelOverlap="greedy"))
st.sidebar.write("Data reluată:",p["data_cunoscuta"])
st.sidebar.write("Sursa:",p["sursa"])
st.sidebar.write("Model:",p["model"])
st.sidebar.caption("Predicția de mâine este din baza SQLite, nu este recalculată în frontend.")

st.subheader("Date meteo și bilanț astăzi")
a,b,c,d=st.columns(4)
a.metric("Citiri SQLite",f"{len(date)} / 72")
b.metric("Ploaie",f"{rows['ploaie_mm'].sum():.2f} mm")
c.metric("Apă administrată",f"{rows['irigare_l'].sum():.2f} L")
final=rows["rezerva_finala_mm"].iloc[-1]
d.metric("Rezervă finală",f"{final:.2f} mm")

st.subheader(f"Predicția AI pentru {p['data_tinta']}")
ai=float(p["et0_ai"]); base=float(p["et0_regula"])
a,b,c=st.columns(3)
a.metric("ET₀ prezis de AI",f"{ai:.3f} mm/zi")
b.metric("Regulă simplă",f"{base:.3f} mm/zi")
c.metric("Zile cunoscute de model",len(istoric))
st.caption("Ultima zi cunoscută: "+p["data_cunoscuta"]+". Gateway-ul a rulat modelul din Colab; backend-ul a salvat predicția după HTTP 201.")
st.subheader("Plan orientativ pentru mâine, fără ploaie")
potential=ai*cfg.kc
estimare=max(0.0,final-potential)
doza=max(0.0,cfg.tinta-estimare) if estimare<=cfg.prag else 0.0
if doza>0:
    st.warning(f"Rezerva ar putea ajunge la {estimare:.2f} mm. Modelul indică necesitatea verificării și a unei udări de până la {doza*cfg.suprafata:.2f} L în acest scenariu.")
else:
    st.success(f"Rezerva estimată la sfârșitul zilei de mâine: {estimare:.2f} mm > pragul {cfg.prag:g} mm. Nu este necesară o udare anticipată în acest scenariu; monitorizarea continuă.")
st.caption("Scenariu fără ploaie și fără udare în cursul zilei. Nu este o prognoză de precipitații și nu comandă o pompă fizică. Decizia efectivă rămâne bazată pe bilanțul actual.")

st.subheader("Evoluția rezervei și udarea astăzi")
lung=rows[["ora","rezerva_inainte_pompa_mm","rezerva_finala_mm"]].rename(columns={"rezerva_inainte_pompa_mm":"Înainte de udare","rezerva_finala_mm":"După udare"}).melt(id_vars="ora",var_name="serie",value_name="rezerva")
line=alt.Chart(lung).mark_line(point=True).encode(x=x,y=alt.Y("rezerva:Q",title="Rezervă (mm)",scale=alt.Scale(domain=[0,cfg.capacitate])),
    color=alt.Color("serie:N",title=None,scale=alt.Scale(domain=["Înainte de udare","După udare"],range=["#e78a3b","#3bad83"])),
    tooltip=["ora","serie",alt.Tooltip("rezerva:Q",format=".2f")])
prag=alt.Chart(pd.DataFrame({"prag":[cfg.prag]})).mark_rule(color="#e15e5e",strokeDash=[6,4]).encode(y="prag:Q")
st.altair_chart((line+prag).properties(height=240),use_container_width=True)
st.altair_chart(alt.Chart(rows).mark_bar(color="#3588c8").encode(x=x,y=alt.Y("irigare_l:Q",title="Litri administrați"),tooltip=["ora","irigare_l","durata_pompa_min"]).properties(height=150),use_container_width=True)

st.subheader("Datele meteo folosite în simulare")
st.altair_chart(alt.Chart(meteo).mark_line(point=True,color="#e78a3b").encode(x=x,y=alt.Y("temperatura:Q",title="°C",scale=alt.Scale(zero=False)),tooltip=["ora","temperatura"]).properties(height=170,title="Temperatură"),use_container_width=True)
weather=rows[["ora","ploaie_mm","et0_mm"]].rename(columns={"ploaie_mm":"Ploaie","et0_mm":"ET₀"}).melt(id_vars="ora",var_name="serie",value_name="mm")
st.altair_chart(alt.Chart(weather).mark_line(point=True).encode(x=x,y=alt.Y("mm:Q",title="mm"),color=alt.Color("serie:N",title=None),tooltip=["ora","serie","mm"]).properties(height=200,title="Ploaie și ET₀"),use_container_width=True)
with st.expander("Cele 7 zile trimise modelului la edge"):
    st.dataframe(pd.DataFrame([json.loads(r) for r in istoric["pachet"]]),hide_index=True,use_container_width=True)
with st.expander("Predicția stocată în SQLite"):
    st.dataframe(pd.DataFrame([p]),hide_index=True,use_container_width=True)
st.caption("Modelul a fost antrenat pe date istorice, evaluat separat. Generarea unei predicții nu validează automat economia de apă.")
