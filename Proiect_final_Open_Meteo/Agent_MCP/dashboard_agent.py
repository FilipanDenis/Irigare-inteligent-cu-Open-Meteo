"""Interfață locală pentru agentul Ollama + MCP."""
import asyncio
import streamlit as st
from agent import intreaba, MODEL

st.title("🌱 Agent conversațional pentru irigare")
st.caption("LLM local Qwen3 4B · MCP · Datele proiectului · Acces numai pentru citire")
st.markdown("**Întrebare → Qwen3 (Ollama) → unelte MCP → SQLite și rezultatele experimentelor → răspuns în română**")
st.sidebar.header("Mod de lucru")
auto=st.sidebar.checkbox("LLM alege unealta (mai lent)",value=False)
st.sidebar.caption("În modul rapid, host-ul selectează unealta MCP și trimite rezultatul către LLM într-o singură cerere.")
st.sidebar.header("Exemple")
st.sidebar.write("Trebuie să irig mâine?")
st.sidebar.write("Ce temperatură a fost la 13:00?")
st.sidebar.write("Câtă apă am economisit în iulie?")
st.sidebar.write("Cât de precis este modelul AI?")
st.sidebar.info("Azi/mâine = data reluată în simulare și ziua următoare. Nicio comandă nu este trimisă unei pompe fizice.")
st.sidebar.caption("Fiecare întrebare este independentă; consultați rezultatul MCP de sub răspuns.")
if "chat" not in st.session_state:
    st.session_state.chat=[]
if st.sidebar.button("Curăță conversația"):
    st.session_state.chat=[]

def afiseaza(m):
    with st.chat_message(m["role"]):
        st.markdown(m["text"])
        if m.get("trace"):
            with st.expander("Dovada apelurilor MCP"):
                for t in m["trace"]:
                    st.write(t["unealta"]+" · "+t["apel"])
                    st.json(t["argumente"])
                    st.json(t["rezultat"])

def eroare_mesaj(e):
    if isinstance(e,BaseExceptionGroup):
        return "; ".join(eroare_mesaj(x) for x in e.exceptions)
    return str(e)

for m in st.session_state.chat:
    afiseaza(m)
q=st.chat_input("Întreabă despre simulare sau irigarea de mâine…")
if q:
    user={"role":"user","text":q}
    st.session_state.chat.append(user);afiseaza(user)
    with st.spinner("Modelul local citește datele prin MCP…"):
        try:
            ans, trace=asyncio.run(intreaba(q,MODEL,rapid=not auto))
            m={"role":"assistant","text":ans,"trace":trace}
            st.session_state.chat.append(m);afiseaza(m)
        except Exception as e:
            st.error("Agentul nu a putut răspunde: "+eroare_mesaj(e))
            st.info("Verifică serverul Ollama, modelul qwen3:4b și rulează agent.py --test-mcp.")
