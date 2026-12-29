"""Interfața unificată a proiectului: navigare prin toate etapele."""
from pathlib import Path
import sys,runpy,json
import streamlit as st
DOSAR=Path(__file__).resolve().parent
st.set_page_config(page_title="Irigare inteligentă cu Open-Meteo",page_icon="🌱",layout="wide")
st.sidebar.title("🌱 Proiect IoT")
pages={"Sistem integrat (Edge AI)":"Integrare_AI/dashboard_integrat.py",
       "Date meteo – CP05":"CP05_irigare/dashboard.py",
       "Sol și pompă":"Simulare_irigare/dashboard_irigare.py",
       "Comparație irigare":"Comparatie_irigare/dashboard_comparatie.py",
       "Model ML – evaluare":None,
       "Agent conversațional MCP":"Agent_MCP/dashboard_agent.py"}
page=st.sidebar.radio("Navigare",list(pages))
st.sidebar.divider()
if pages[page]:
    path=DOSAR/pages[page]
    sys.path.insert(0,str(path.parent))
    try:
        runpy.run_path(str(path),run_name="__main__")
    finally:
        sys.path.remove(str(path.parent))
else:
    m=json.loads((DOSAR/"AI_ET0/metrici.json").read_text(encoding="utf-8"))
    st.title("🌱 Model AI – predicția ET₀ de mâine")
    st.caption("Date istorice Open-Meteo · Baia Mare · antrenare în Colab · evaluare temporală")
    st.write("Model selectat:",m["model"])
    a,b,c=st.columns(3)
    a.metric("Exemple train",m["n_train"]);b.metric("Exemple validare",m["n_validation"]);c.metric("Exemple test",m["n_test"])
    a,b,c=st.columns(3)
    a.metric("MAE Random Forest",f"{m['test_ai']['mae']:.4f} mm/zi")
    b.metric("MAE regulă simplă",f"{m['test_baseline']['mae']:.4f} mm/zi")
    c.metric("Îmbunătățire",f"{m['imbunatatire_mae_pct']:.2f}%")
    st.image(str(DOSAR/"AI_ET0/evaluare_ai.png"))
    st.caption("Modelul estimează ET₀ pentru ziua următoare din datele disponibile până astăzi. Nu prezice umiditatea solului; nu atribuim economia simulată direct modelului ML.")
