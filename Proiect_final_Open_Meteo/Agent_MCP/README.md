# Agent LLM cu MCP – irigare inteligentă

Ultima componentă a proiectului: un LLM local consultă datele prin Model Context Protocol și explică recomandările. Nu este același model cu Random Forest de la edge. Random Forest prezice ET₀; LLM-ul formulează răspunsuri pe baza informațiilor obținute prin MCP.

## Structură

Pune Agent_MCP lângă Integrare_AI, AI_ET0, Simulare_irigare și Comparatie_irigare. Rulează mai întâi demo_ai.py în Integrare_AI dacă nu ai creat încă baza SQLite.

- **server_mcp.py** – server FastMCP oficial. Unelte: rezumat_irigare, scenariu_maine, citire_orara, comparatie_lunara, evaluare_ai. Deschide SQLite cu mode=ro.
- **agent.py** – host MCP. Descoperă uneltele prin list_tools, transmite schemele către Ollama, execută call_tool prin MCP (stdio) și returnează rezultatele către LLM.
- **dashboard_agent.py** – interfață conversațională Streamlit. Arată răspunsul și dovada apelurilor MCP.

## 1. Instalare

Ollama pentru Linux (documentație: https://docs.ollama.com/linux):
```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen3:4b
```

Dacă Ollama nu răspunde, rulează `ollama serve` într-un alt terminal (dacă serviciul nu este deja pornit). Modelul are aproximativ 2,5 GB; descărcarea se face o dată. După descărcare, inferența se face local, prin http://127.0.0.1:11434, fără token sau API plătit.

Din folderul Agent_MCP:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python agent.py --test-mcp
```

Testul confirmă accesul MCP la cele cinci unelte, independent de Ollama.

## 2. Rulare agent

În terminal:
```bash
python agent.py "Trebuie să irig mâine?"
```

Sau în browser:
```bash
python -m streamlit run dashboard_agent.py --server.port 8505
```

Deschide http://localhost:8505. Întreabă modelul și deschide „Dovada apelurilor MCP” pentru a vedea rezultatul brut returnat de server. Pe CPU, răspunsul poate dura mai mult.

## Întrebări pentru demonstrație

- Trebuie să irig mâine?
- Ce temperatură a fost la 13:00?
- Câtă apă am economisit în iulie?
- Cât de precis este modelul AI?
- Dacă mâine presupunem 3 mm de ploaie, ce rezervă ar rămâne?

## Limitări și verificare

„Azi” este 1 iulie 2026 în demonstrație, „mâine” este 2 iulie. Scenariul fără ploaie folosește ET₀ prezis de modelul de la edge. Bilanțul zilnic este simplificat; nu avem prognoza de ploaie și nu acționăm o pompă fizică. Dacă modelul mic nu alege singur o unealtă, hostul poate apela MCP ca fallback (marcat în dovada apelului). Modelul poate formula imperfect; valorile brute MCP sunt verificabile.

Testul efectiv pe protocol MCP a validat toate cele 5 unelte și datele SQLite. Test de integrare a buclei host-LLM cu răspuns simulat a confirmat apelarea și returnarea rezultatelor. Generarea efectivă a răspunsului cu Qwen3 trebuie verificată pe Fedora după descărcarea modelului.

Surse: https://py.sdk.modelcontextprotocol.io/ ; https://docs.ollama.com/capabilities/tool-calling ; https://ollama.com/library/qwen3:4b
