# Integrare AI în gateway

Acest folder extinde CP05, fără să modifice fișierele CP05. Se așază lângă CP05_irigare, Simulare_irigare și AI_ET0. Folosește modelul JSON antrenat în Colab din AI_ET0.

## Rulare

```bash
python3 demo_ai.py
~/Downloads/CP05_irigare/.venv/bin/python -m streamlit run dashboard_integrat.py --server.port 8504
```

Deschide http://localhost:8504. Calea către mediul virtual poate fi adaptată.

## Lanțul

- Cei trei senzori orari trimit 72 de citiri pentru 1 iulie 2026 prin TCP (temperatură, ploaie, ET₀). Gateway-ul păstrează regulile edge din CP04/CP05.
- Senzorul suplimentar `senzor_zilnic.py` transmite **numai cele șapte zile cunoscute** (25 iunie–1 iulie), prin TCP. Nu transmite date din 2 iulie.
- Gateway-ul validează istoricul, încarcă modelul JSON Random Forest din AI_ET0 și execută inferența local, fără scikit-learn. Trimite predicția pentru 2 iulie prin POST /predictii.
- Backend-ul stochează în SQLite citirile orare, 7 pachete zilnice și o predicție. Backend-ul **nu calculează** predicția; returnează HTTP 201 după salvare.
- Dashboard-ul citește SQLite, afișează bilanțul actual (folosind modelul solului din Simulare_irigare) și predicția calculată la edge.
- Scenariul pentru mâine este fără ploaie și fără udare în cursul zilei. Nu este o prognoză de precipitații; nu comandă o pompă fizică. Dacă rezerva din scenariu e sub prag, recomandă verificare și udare în simulare.

## Rezultate

Pentru datele din arhivele incluse în etapele anterioare, modelul a prezis ET₀ = 5,032 mm/zi pentru 2 iulie din istoricul cunoscut până la 1 iulie. Regula simplă = 5,350 mm/zi. Suma ET₀ din datele orare CP05 este 5,36 mm, diferă ușor de valoarea zilnică Open-Meteo din cauza preciziei/rotunjirii seriilor.

Rezerva de apă la sfârșitul zilei este 14,56 mm. În scenariul orientativ fără ploaie, 14,56 − 5,032 = 9,528 mm, peste pragul 8 mm. De aceea nu recomandăm o udare anticipată. Modelul poate greși; decizia reală a simulării se reevaluează cu datele disponibile. Rezultatele pe lună ale strategiei adaptive au fost obținute fără AI și fără prognoză; nu atribuim acea economie modelului ML.

Jurnalele gateway-ului și backend-ului se găsesc în rulari/<rulare>/gateway.log și backend.log. Predicția din SQLite este verificată automat cu modelul exportat.

## Limitări

Date istorice modelate, senzori virtuali, transport TCP și HTTP. Nu există pompă fizică sau prognoză istorică disponibilă dinainte. Agentul LLM/MCP este pasul următor.
