# Irigare inteligentă cu Open-Meteo

**Echipa:** Filipan Cristian Denis și Oana Rareș  
**Disciplina:** Tehnici de programare în IoT (TPI)

Simulare de irigare pe laptop, cu date istorice Open-Meteo pentru Baia Mare. Datele trec prin procese distincte; modelul de predicție ET₀ rulează la edge, iar agentul conversațional citește rezultatele prin MCP.

## Pornire

Pe Fedora, cu Ollama deja instalat și modelul qwen3:4b descărcat:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python porneste.py
```

Deschide http://localhost:8506. Un singur meniu permite acces la sistemul integrat, CP05, sol și pompă, comparație, evaluare ML și agent LLM.
Pentru verificarea lanțului fără browser: `python porneste.py --test`. Pentru relansare fără a rula din nou simulările: `python -m streamlit run app.py --server.port 8506`.

Nu e necesară reantrenarea modelului și nu trebuie descărcate din nou arhivele Open-Meteo. Ollama poate fi obținut de la https://ollama.com; comanda `ollama pull qwen3:4b` descarcă modelul local. Navigarea în celelalte pagini funcționează și fără Ollama; doar agentul conversațional necesită serverul local.

## Arhitectura

```
Open-Meteo (arhivă)
   ├─ 3 senzori virtuali orari ─TCP─┐
   └─ 7 zile context meteo ─TCP─────┤
                                  Gateway/edge (validare + Random Forest)
                                               │ HTTP 201 după salvare
                                           Backend/cloud simulat
                                               │
                                            SQLite
                                 ┌─────────────┴─────────────┐
                            Dashboard + bilanț         Server MCP read-only
                            + pompă virtuală          Agent LLM local
```

## Etape verificate

| Etapă | Rezultat |
|---|---|
| CP05 | 72/72 citiri corecte de la senzor la frontend |
| Sol/pompă | la 17:00 rezervă 7,98 mm, udare 7,02 L, deficit ET zero |
| Comparație | iulie 2026: 161,20 L fix vs 93,60 L adaptiv; 41,94% economie, ambele fără deficit ET |
| ML | model Random Forest, train 1820 / validare 365 / test 212; MAE 0,4812 vs 0,4961 mm/zi |
| Integrare | 72 orare, 7 zilnice, o predicție salvată în SQLite (5,032 mm/zi pentru 2 iulie 2026) |
| Agent | 5 unelte MCP funcționale; Qwen3 4B răspunde în română pe baza datelor |

CP01–CP04 pot rămâne în repository-ul original, separat de acest pachet final. Fiecare folder păstrează propriul README. Raportul CP05 este în documentatie/.

## Limite

Prototip local, fără senzori fizici sau pompă fizică. Date istorice modelate, nu măsurători ale solului. Transport TCP/HTTP (MQTT din propunerea inițială nu a fost implementat în această versiune). Scenariul pentru mâine este fără ploaie, nu prognoză de precipitații. Strategia adaptivă a fost evaluată offline, independent de modelul AI; economisirea calculată se referă la simulare. 13 zile sub prag înainte de udare, chiar dacă deficitul ET a fost zero. Modelul este evaluat pe date nevăzute, dar nu este perfect și trebuie validat pe alte perioade. Agentul MCP are acces numai pentru citire.

Surse: [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) (CC BY 4.0), [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/), [Ollama](https://docs.ollama.com/capabilities/tool-calling).
