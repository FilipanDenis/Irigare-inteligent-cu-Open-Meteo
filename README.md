# Irigare inteligentă cu Open-Meteo

**Python · TCP / HTTP · SQLite · Streamlit · Random Forest · Ollama · MCP**

**Echipa:** Filipan Cristian Denis și Oana Rareș  
**Disciplina:** Tehnici de programare în IoT (TPI)  
**Stadiu:** Prototip integrat funcțional, testat local pe Fedora.

## Obiectiv

Dezvoltarea unui sistem IoT simulat care colectează date meteo istorice pentru Baia Mare, verifică și stochează citirile, estimează rezerva de apă din sol și adaptează udarea în funcție de necesar. Comparăm irigarea adaptivă cu un program fix și folosim un model ML pentru anticiparea evapotranspirației de referință (ET₀).

Senzorii, solul și pompa sunt simulate; nu este necesar hardware fizic.

## Etapele proiectului

| Etapă | Implementare |
| --- | --- |
| CP01 | Definirea problemei, arhitecturii și ipotezei experimentale |
| [CP02](CP02_irigare/) | Trei senzori virtuali, comunicare TCP, gateway multithread |
| [CP03](CP03_irigare/) | Gateway → backend HTTP → SQLite; confirmări HTTP 201 după salvare |
| [CP04](CP04_irigare/) | Detecția citirilor lipsă și a salturilor la edge; drift la backend |
| [CP05](CP05_irigare/) | Date istorice Open-Meteo și dashboard Streamlit |
| [Proiect final](Proiect_final_Open_Meteo/) | Simularea irigării, comparație, model ML, integrare Edge AI și agent MCP |

## Arhitectura

```text
Open-Meteo (arhivă)
   ├─ 3 senzori virtuali orari ─TCP─┐
   └─ context meteo zilnic ────TCP─┤
                                  Gateway / edge
                                  validare + Random Forest
                                            │ HTTP
                                    Backend / cloud simulat
                                            │
                                          SQLite
                         ┌──────────────────┴─────────────────┐
                 Dashboard Streamlit                     Server MCP
                 bilanț + pompă virtuală                 acces doar citire
                                                         Agent Qwen3 / Ollama
```

[Documentația și instrucțiunile proiectului final](Proiect_final_Open_Meteo/README.md)

## Rezultate experimentale

| Indicator | Rezultat |
| --- | --- |
| Lanț CP05 | 72/72 citiri corecte salvate în SQLite |
| Simulare 1 iulie 2026 | 7,02 L administrați, o pornire a pompei, rezervă finală 14,56 mm |
| Program fix (iulie 2026) | 161,20 L și 31 porniri |
| Program adaptiv (iulie 2026) | 93,60 L și 13 porniri |
| Apă economisită în simulare | 67,60 L (41,94%) |
| Zile cu deficit ET | 0 pentru ambele metode |
| Evaluarea modelului ML | MAE 0,4812 mm/zi față de 0,4961 mm/zi pentru regula simplă; îmbunătățire 3,01% |
| Predicție Edge AI pentru 2 iulie | ET₀ = 5,032 mm/zi |
| Agent MCP | Cinci unelte de consultare a datelor; răspuns în română prin Qwen3 |

**Ipoteză:** economia este de cel puțin 10%, iar proporția zilelor cu deficit ET crește cu cel mult un punct procentual. În experimentul simulat din iulie, ipoteza este susținută. Economia nu este atribuită modelului ML, ci strategiei adaptive bazate pe bilanțul de apă.

## Instalare și pornire

Pe Linux (testat pe Fedora), dintr-o clonă a repository-ului:

```bash
cd Proiect_final_Open_Meteo
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python porneste.py
```

Deschide **http://localhost:8506**.

Dashboard-ul unificat conține șase pagini: sistem integrat (Edge AI), date meteo CP05, sol și pompă, comparația strategiilor, evaluarea ML și agentul conversațional MCP.

Pentru agentul conversațional este necesar [Ollama](https://ollama.com/) instalat și modelul local disponibil:

```bash
ollama pull qwen3:4b
```

Celelalte pagini pot fi utilizate fără Ollama. Modelul Random Forest exportat este inclus; reantrenarea în Colab nu este necesară pentru demonstrație.

Verificare fără browser:

```bash
python porneste.py --test
```

## Documentație

- [Raport CP05](Raport_CP05.pdf)
- [Raport final cu rezultate și capturi](Raport_final_Irigare_Open_Meteo.pdf)
- [Notebook de antrenare ML](Proiect_final_Open_Meteo/AI_ET0/Antrenare_ET0.ipynb)
- [Evaluarea modelului](Proiect_final_Open_Meteo/AI_ET0/evaluare_ai.png)

## Limitări

- Prototip local, fără senzori fizici, Raspberry Pi sau pompă fizică.
- Date istorice meteo modelate; rezerva de apă din sol este estimată printr-un model simplificat.
- Comunicarea implementată este TCP/HTTP; MQTT din propunerea inițială nu este implementat în această versiune.
- Recomandarea pentru ziua următoare folosește un scenariu fără ploaie, nu o prognoză de precipitații.
- Irigarea adaptivă a avut 13 zile sub prag înainte de udare, chiar dacă deficitul ET a fost zero.
- Rezultatele se referă la simularea și perioada analizate; nu demonstrează economie de apă într-un sol real.
- Agentul MCP are acces doar pentru citire și nu controlează echipamente.

## Surse

- [Catalog proiecte TPI](https://cti.ubm.ro/tpi/projects-datasets.html)
- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [Licența datelor Open-Meteo: CC BY 4.0](https://open-meteo.com/en/licence)
- [MCP Python SDK](https://py.sdk.modelcontextprotocol.io/)
- [Ollama](https://ollama.com/)
