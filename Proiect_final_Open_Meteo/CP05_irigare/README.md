# CP05 – Dashboard cu date reale Open-Meteo

Irigare inteligentă cu Open-Meteo · Filipan Cristian Denis și Oana Rareș

CP05 continuă CP04 fără a-l modifica. Folosim date istorice modelate de Open-Meteo pentru Baia Mare (47.65, 23.58), 1 iulie 2026, în fusul Europe/Bucharest. Sunt 24 ore × 3 variabile = 72 citiri. Senzorii sunt virtuali, datele nu sunt inventate.

## Rulare pe Fedora (Python 3)

Extrage folderul CP05_irigare lângă CP04_irigare. Deschide terminalul în CP05_irigare.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python descarca_meteo.py
python demo.py
python -m streamlit run dashboard.py
```

Deschide http://localhost:8501 în browser. Dashboard-ul citește baza SQLite a unei rulări, selectabilă în bara laterală. Oprești cu Ctrl+C. Dacă API-ul nu răspunde, sursa arhivată este deja inclusă: rulează direct `python demo.py` sau `python descarca_meteo.py --json open_meteo_original.json` pentru reconvertire. Poți alege altă zi completă: `python descarca_meteo.py --zi YYYY-MM-DD` (evită zilele schimbării orei).

## Lanțul complet

- `descarca_meteo.py` → API Open-Meteo, păstrează răspunsul JSON, CSV și URL-ul sursă.
- `senzor.py` → trei procese TCP; fiecare redă câte o serie (temperatură, ploaie, ET₀).
- `gateway.py` → edge: verifică ordinea, datele lipsă și spike-urile; trimite citirile backend-ului prin HTTP.
- `backend.py` → cloud simulat local: stochează fiecare citire în SQLite, răspunde HTTP 201 după salvare. Testul CP04 de drift este păstrat ca verificare pe reperul cunoscut al replay-ului; nu reprezintă o măsurare fizică independentă.
- `demo.py` → pornește procesele, verifică numărul mesajelor și toate valorile/timestamp-urile/unitățile/sursele. Fiecare rulare are DB și loguri separate, în `rulari/`.
- `dashboard.py` → citește SQLite (nu CSV) și afișează indicatori, grafice, tabel selectabil pe oră, plus toate citirile.

## Testul

Pentru datele din arhiva inclusă, mesajul de la ora 13:00 are temperatura 29,4 °C, precipitații 0,30 mm și ET₀ 0,56 mm. Gateway-ul primește confirmare HTTP 201, backend-ul stochează, dashboard-ul afișează. Valorile pot diferi dacă serviciul actualizează arhiva. Ploaia și ET₀ orare reprezintă cantități în intervalul orar precedent. Ploaia 0 este o valoare, NULL este lipsa citirii.

CP05 demonstrează fluxul și vizualizarea datelor. Nu pretindem că avem pompă fizică, MQTT, model ML ori agent LLM deja implementate. Comunicarea existentă TCP/HTTP este păstrată. Aceste componente suplimentare rămân pentru final.

Date: [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), [CC BY 4.0](https://open-meteo.com/en/licence). Vezi și sursa.txt.

## Capturi pentru raport

1. În terminal, rulează `python demo.py` și fă o captură cu cele 72 de confirmări și citiri.
2. Deschide dashboard-ul, fă o captură cu indicatorii și cele trei grafice.
3. Derulează la „Urmărirea unei citiri”, selectează 13:00 și fă o captură cu cele trei rânduri din SQLite.
