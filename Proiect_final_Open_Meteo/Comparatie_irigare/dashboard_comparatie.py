"""Vizualizare experiment retrospectiv: program fix vs irigare adaptivă."""
import altair as alt
import pandas as pd
import streamlit as st
from comparatie import evalueaza, CFG, ORA_FIXA

st.title("🌱 Program fix vs irigare adaptivă")
st.caption("Experiment cu date istorice Open-Meteo · Baia Mare · 1–31 iulie 2026")

@st.cache_data(show_spinner=False)
def calculeaza():
    return evalueaza()

r=calculeaza(); f,a=r["fix"],r["adaptiv"]
st.markdown(f"**Calibrare separată:** în iunie 2026 am calculat doza fixă de {r['doza_mm']:.1f} mm/zi la ora {ORA_FIXA}. În iulie, ambele metode pornesc cu {CFG.initial:g} mm și folosesc exact aceeași vreme.")
c1,c2,c3,c4=st.columns(4)
c1.metric("Program fix",f"{f['apa_l']:.2f} L")
c2.metric("Adaptiv",f"{a['apa_l']:.2f} L")
c3.metric("Apă economisită",f"{f['apa_l']-a['apa_l']:.2f} L",f"{r['economie_pct']:.2f}%" if r['economie_pct'] is not None else "N/A")
c4.metric("Zile cu deficit ET",f"{a['deficit_zile']} / {a['zile']}",f"{r['diferenta_deficit_pp']:+.2f} pp")

df=pd.DataFrame(r["zilnic"])
df["data"]=pd.to_datetime(df["zi"])
x=alt.X("data:T",title="Ziua",axis=alt.Axis(format="%d %b",labelAngle=-45))
colors=alt.Color("metoda:N",title=None,scale=alt.Scale(domain=["Program fix","Adaptiv"],range=["#e78a3b","#3bad83"]))
st.subheader("Consum cumulat de apă")
st.altair_chart(alt.Chart(df).mark_line(point=True,strokeWidth=2.5).encode(
    x=x,y=alt.Y("apa_cumulata_l:Q",title="Litri cumulați"),color=colors,
    tooltip=[alt.Tooltip("data:T",title="Data",format="%d.%m"),"metoda",alt.Tooltip("apa_cumulata_l:Q",title="Total (L)",format=".2f")]
).properties(height=270),use_container_width=True)

st.subheader("Udarea zilnică")
st.altair_chart(alt.Chart(df).mark_bar().encode(
    x=alt.X("zi:O",title="Ziua",axis=alt.Axis(labelAngle=-60)),xOffset="metoda:N",
    y=alt.Y("apa_l:Q",title="Litri/zi"),color=colors,
    tooltip=["zi","metoda",alt.Tooltip("apa_l:Q",title="Litri",format=".2f")]
).properties(height=230),use_container_width=True)

st.subheader("Rezerva de apă la sfârșitul fiecărei zile")
st.altair_chart(alt.Chart(df).mark_line(point=True).encode(
    x=x,y=alt.Y("rezerva_mm:Q",title="mm",scale=alt.Scale(domain=[0,CFG.capacitate])),
    color=colors,tooltip=["zi","metoda",alt.Tooltip("rezerva_mm:Q",format=".2f")]
).properties(height=230),use_container_width=True)
st.caption("Rezerva evoluează separat pentru fiecare metodă, fără resetare zilnică.")

st.subheader("Indicatori de evaluare")
indicatori=[
    ("Apă administrată (L)","apa_l"),("Porniri pompă","porniri"),
    ("Zile cu deficit ET","deficit_zile"),("Zile cu deficit ET (%)","deficit_pct"),
    ("Deficit ET total (mm)","deficit_mm"),("Zile sub prag înainte de udare","sub_prag_zile"),
    ("Drenaj (mm)","drenaj_mm"),("Rezervă minimă înainte de udare (mm)","rezerva_minima_mm"),
    ("Rezervă finală (mm)","rezerva_finala_mm")
]
tabel=pd.DataFrame([{"Indicator":n,"Program fix":round(f[k],2),"Adaptiv":round(a[k],2)} for n,k in indicatori])
st.dataframe(tabel,hide_index=True,use_container_width=True)
if r["ipoteza"]:
    st.success("Ipoteza este susținută în acest experiment: economie de cel puțin 10% și creșterea zilelor cu deficit ET cu cel mult 1 punct procentual.")
else:
    st.warning("Ipoteza nu este susținută în acest experiment.")
st.info(f"Interpretare: ambele au deficit ET zero, însă strategia adaptivă a coborât sub pragul de {CFG.prag:g} mm în {a['sub_prag_zile']} zile, înainte de udare. Pragul de pornire nu este identic cu deficitul ET. Diferența de rezervă finală este de {a['rezerva_finala_mm']-f['rezerva_finala_mm']:+.2f} mm.")
st.caption("Model simplificat pe 1 m², Kc=1; nu include prognoză și nu dovedește economie într-un sol real. Comparație offline cu arhiva Open-Meteo; lanțul TCP/HTTP și SQLite este demonstrat separat în CP05.")
st.download_button("Descarcă rezultatele zilnice CSV",pd.DataFrame(r["zilnic"]).to_csv(index=False).encode("utf-8"),"rezultate_zilnice.csv","text/csv")
