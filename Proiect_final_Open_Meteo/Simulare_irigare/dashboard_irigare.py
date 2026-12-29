"""Interfață pentru modelul solului și pompa virtuală. Date din SQLite CP05."""
from pathlib import Path
import sqlite3

import altair as alt
import pandas as pd
import streamlit as st
from simulare import Config, citeste_meteo, simuleaza

DOSAR = Path(__file__).resolve().parent
CP05 = DOSAR.parent / "CP05_irigare"

st.title("🌱 Simularea irigării inteligente")
st.caption("Rezerva de apă din sol și pompa virtuală · Baia Mare · Date istorice Open-Meteo")
st.markdown("**Open-Meteo → senzori → gateway → backend → SQLite → bilanțul de apă → pompă virtuală**")
st.sidebar.header("Sursa datelor")
dbs = sorted((CP05/"rulari").glob("*/citiri.db"), key=lambda p:p.stat().st_mtime, reverse=True)
if not dbs:
    st.error("Nu găsesc baza SQLite. Așază Simulare_irigare lângă CP05_irigare și rulează demo.py în CP05.")
    st.stop()
db = st.sidebar.selectbox("Rulare CP05",dbs,format_func=lambda p:p.parent.name)
st.sidebar.header("Parametri ai solului")
suprafata = st.sidebar.number_input("Suprafață (m²)",0.1,1000.0,1.0,0.5)
capacitate = st.sidebar.number_input("Capacitate (mm)",1.0,200.0,20.0,1.0)
initial = st.sidebar.number_input("Rezervă inițială (mm)",0.0,200.0,12.0,1.0)
prag = st.sidebar.number_input("Prag pornire (mm)",0.0,200.0,8.0,1.0)
tinta = st.sidebar.number_input("Țintă udare (mm)",0.1,200.0,15.0,1.0)
debit = st.sidebar.number_input("Debit virtual (L/min)",0.1,100.0,2.0,0.5)
kc = st.sidebar.number_input("Coeficient cultură Kc",0.0,2.0,1.0,0.1)
st.sidebar.caption("Parametri demonstrativi, nu măsurători ale unui sol real. 1 mm pe 1 m² = 1 L.")
try:
    cfg = Config(suprafata,capacitate,initial,prag,tinta,debit,kc)
    df = pd.DataFrame(simuleaza(citeste_meteo(db),cfg))
except (OSError,ValueError,sqlite3.Error) as e:
    st.error(str(e))
    st.stop()

df["ora"] = df["timestamp"].str[11:16]
ore = list(df["ora"])
zi = df["timestamp"].iloc[0][:10]
st.subheader(f"Bilanțul zilei · {zi}")
porniri = df[df["irigare_l"]>0]
c1,c2,c3,c4=st.columns(4)
c1.metric("Apă administrată",f"{df['irigare_l'].sum():.2f} L")
c2.metric("Porniri pompă",len(porniri))
c3.metric("Rezervă finală",f"{df['rezerva_finala_mm'].iloc[-1]:.2f} mm")
c4.metric("Deficit de apă",f"{df['deficit_mm'].sum():.2f} mm")

st.subheader("Rezerva de apă din sol")
st.caption("Linia înainte de udare arată rezerva după ploaie și ET₀; linia după udare include apa furnizată de pompa virtuală.")
lung = df[["ora","rezerva_inainte_pompa_mm","rezerva_finala_mm"]].rename(columns={
    "rezerva_inainte_pompa_mm":"Înainte de udare","rezerva_finala_mm":"După udare"
}).melt(id_vars="ora",var_name="serie",value_name="rezerva")
x=alt.X("ora:O",title="Ora locală",sort=ore,axis=alt.Axis(labelAngle=0,labelOverlap="greedy"))
linii=alt.Chart(lung).mark_line(point=True,strokeWidth=2.5).encode(
    x=x, y=alt.Y("rezerva:Q",title="Rezervă (mm)",scale=alt.Scale(domain=[0,cfg.capacitate])),
    color=alt.Color("serie:N",title=None,scale=alt.Scale(domain=["Înainte de udare","După udare"],range=["#ed9a36","#3bad83"])),
    tooltip=["ora","serie",alt.Tooltip("rezerva:Q",format=".2f")]
)
prag_line=alt.Chart(pd.DataFrame({"prag":[cfg.prag]})).mark_rule(color="#e15e5e",strokeDash=[6,4],strokeWidth=2).encode(y="prag:Q")
st.altair_chart((linii+prag_line).properties(height=280),use_container_width=True)
st.caption(f"Linie roșie: pragul de pornire = {cfg.prag:g} mm. Ținta după udare = {cfg.tinta:g} mm.")

st.subheader("Activarea pompei virtuale")
bars=alt.Chart(df).mark_bar(color="#3588c8",cornerRadiusTopLeft=3,cornerRadiusTopRight=3).encode(
    x=x,y=alt.Y("irigare_l:Q",title="Apă administrată (L)"),
    tooltip=[alt.Tooltip("ora:O",title="Ora"),alt.Tooltip("irigare_l:Q",title="Litri",format=".2f"),
             alt.Tooltip("durata_pompa_min:Q",title="Durată (min)",format=".2f")]
)
st.altair_chart(bars.properties(height=175),use_container_width=True)
if porniri.empty:
    st.info("Pompa nu a trebuit pornită în ziua simulată.")
else:
    for r in porniri.to_dict("records"):
        st.success(f"{r['ora']} · rezerva a scăzut la {r['rezerva_inainte_pompa_mm']:.2f} mm → pompă PORNITĂ {r['durata_pompa_min']:.2f} min → {r['irigare_l']:.2f} L → pompă OPRITĂ, rezervă {r['rezerva_finala_mm']:.2f} mm.")

st.subheader("Vremea și bilanțul")
c1,c2,c3=st.columns(3)
c1.metric("Ploaie",f"{df['ploaie_mm'].sum():.2f} mm")
c2.metric("ET₀",f"{df['et0_mm'].sum():.2f} mm")
c3.metric("Drenaj",f"{df['drenaj_mm'].sum():.2f} mm")
met = df[["ora","ploaie_mm","et0_mm"]].rename(columns={"ploaie_mm":"Ploaie","et0_mm":"ET₀"}).melt(id_vars="ora",var_name="serie",value_name="mm")
meteo=alt.Chart(met).mark_line(point=True).encode(x=x,y=alt.Y("mm:Q",title="mm"),
    color=alt.Color("serie:N",title=None,scale=alt.Scale(domain=["Ploaie","ET₀"],range=["#3588c8","#3bad83"])),
    tooltip=["ora","serie",alt.Tooltip("mm:Q",format=".2f")])
st.altair_chart(meteo.properties(height=220),use_container_width=True)
with st.expander("Toate cele 24 de ore"):
    st.dataframe(df.round(3),hide_index=True,use_container_width=True)
st.download_button("Descarcă rezultatul CSV",df.to_csv(index=False).encode("utf-8"),"simulare_irigare.csv","text/csv")
st.caption("Regulă deterministă pe bilanțul actual (nu ML, nu prognoză). Pompa este doar simulată; nu controlează echipamente fizice.")
