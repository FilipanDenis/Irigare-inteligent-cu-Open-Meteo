"""Frontend Streamlit: citește numai SQLite, nu fișierul CSV."""
from contextlib import closing
from pathlib import Path
import sqlite3

import altair as alt
import pandas as pd
import streamlit as st

DOSAR = Path(__file__).resolve().parent
st.set_page_config(page_title="Irigare inteligentă • CP05", page_icon="🌱", layout="wide")
st.title("🌱 Irigare inteligentă cu Open-Meteo")
st.caption("CP05 · Baia Mare · Date istorice orare · Ora locală Europe/Bucharest")
st.markdown("**Open-Meteo → senzori virtuali → gateway (edge) → backend (cloud) → SQLite → dashboard**")
rulari = sorted((DOSAR / "rulari").glob("*/citiri.db"), key=lambda p:p.stat().st_mtime, reverse=True)
if not rulari:
    st.info("Rulează mai întâi python demo.py pentru a crea o bază de date.")
    st.stop()
st.sidebar.header("Sursa datelor")
db = st.sidebar.selectbox("Rulare SQLite", rulari, format_func=lambda p: p.parent.name)
with closing(sqlite3.connect(f"{db.resolve().as_uri()}?mode=ro", uri=True)) as con:
    date = pd.read_sql_query("SELECT senzor,nr,timestamp,valoare,unitate,stare,abatere,drift,sursa FROM citiri ORDER BY timestamp,senzor", con)
if date.empty:
    st.warning("Baza de date nu conține citiri.")
    st.stop()
zi = date["timestamp"].iloc[0][:10]
st.sidebar.write("Data simulată:", zi)
st.sidebar.write("Sursa:", ", ".join(sorted(date["sursa"].unique())))
st.sidebar.markdown("[Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)")
st.sidebar.caption("Date istorice modelate, nu măsurători ale unui senzor fizic.")
data = date.pivot(index="timestamp", columns="senzor", values="valoare").reset_index()
data["ora"] = data["timestamp"].str[11:16]
st.subheader(f"Rezumatul zilei · {zi}")
a,b,c,d = st.columns(4)
a.metric("Citiri SQLite", f"{len(date)} / 72")
b.metric("Temperatură maximă", f"{data['temperatura'].max():.1f} °C")
c.metric("Ploaie totală", f"{data['ploaie'].sum():.2f} mm")
d.metric("ET₀ total", f"{data['et0'].sum():.2f} mm")

def grafic(camp, titlu, unitate, culoare, bare=False):
    base = alt.Chart(data).encode(
        x=alt.X("ora:O", title="Ora locală", sort=list(data["ora"]), axis=alt.Axis(labelAngle=0, labelOverlap="greedy")),
        y=alt.Y(f"{camp}:Q", title=unitate, scale=alt.Scale(zero=bare or camp=="et0")),
        tooltip=[alt.Tooltip("ora:O",title="Ora"), alt.Tooltip(f"{camp}:Q",title=titlu,format=".2f")],
    )
    chart = base.mark_bar(color=culoare,cornerRadiusTopLeft=3,cornerRadiusTopRight=3) if bare else base.mark_line(point=True, color=culoare, strokeWidth=2.5)
    st.altair_chart(chart.properties(height=175, title=titlu), use_container_width=True)

st.subheader("Evoluția pe parcursul zilei")
grafic("temperatura","Temperatură","°C","#E28439")
grafic("ploaie","Precipitații","mm","#3182CB",bare=True)
grafic("et0","Evapotranspirație de referință (ET₀)","mm","#37956F")
st.subheader("Urmărirea unei citiri")
ora = st.selectbox("Alege ora", list(data["ora"]), index=list(data["ora"]).index("13:00") if "13:00" in list(data["ora"]) else 0)
tr = date[date["timestamp"].str[11:16] == ora][["timestamp","senzor","valoare","unitate","stare","sursa"]]
st.dataframe(tr, hide_index=True, use_container_width=True)
st.caption("Tabelul și graficele sunt construite din aceeași bază SQLite. Valoarea 0 mm înseamnă fără precipitații; NULL înseamnă citire lipsă.")
with st.expander("Toate citirile stocate"):
    st.dataframe(date, hide_index=True, use_container_width=True)
st.caption("ET₀ este o estimare de referință, nu umiditate a solului. CP05 demonstrează fluxul de date; decizia de irigare și AI rămân etape ulterioare.")
