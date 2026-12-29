# Comparație – program fix vs irigare adaptivă

Experiment retrospectiv, continuarea simulării solului și pompei. Această etapă folosește o arhivă meteo mai lungă, fără a modifica CP05 sau simularea precedentă.

## Rulare

Extrage folderul Comparatie_irigare lângă CP05_irigare și Simulare_irigare.

```bash
python3 comparatie.py
python3 -m unittest -v
~/Downloads/CP05_irigare/.venv/bin/python -m streamlit run dashboard_comparatie.py --server.port 8503
```

Dacă proiectul nu e în Downloads, adaptează calea Python. Deschide http://localhost:8503. Datele JSON sunt incluse, nu trebuie redescarcate.

## Metodologie

- Date istorice modelate Open-Meteo (47.65, 23.58, Europe/Bucharest): iunie 2026 pentru calibrare (720 ore), iulie 2026 pentru evaluare (744 ore).
- Modelul solului identic cu etapa anterioară: suprafață 1 m², capacitate 20 mm, rezervă inițială 12 mm, prag 8 mm, țintă 15 mm, Kc=1, debit virtual 2 L/min.
- Program fix: aceeași doză la ora 06:00, indiferent de vreme. Calibrăm **numai pe iunie**, căutând doza minimă în pași de 0,1 mm care nu produce deficit ET în iunie și lasă la sfârșit cel puțin rezerva de pornire. Rezultă 5,2 mm/zi (5,2 L/zi pe 1 m²).
- Adaptiv: udare la cel mult 8 mm, până la 15 mm. Folosește doar ploaia și ET₀ ale intervalului precedent, fără acces la vremea viitoare. Nu este încă model AI.
- Evaluarea pornește separat la 1 iulie, cu aceeași rezervă de 12 mm; rezerva se transmite de la o oră la alta și de la o zi la alta. Calculăm apa aplicată, numărul pornirilor, zilele cu deficit ET, drenajul, rezerva finală și zilele sub prag.
- Deficit ET = cererea ET estimată care nu poate fi satisfăcută de apa disponibilă. O zi cu deficit are cel puțin un interval cu deficit pozitiv. Zilele sub prag se raportează separat.
- Ipoteza din propunere: economie >= 10%, creșterea zilelor cu deficit ET <= 1 punct procentual. Este testată, nu impusă.
- Experiment offline pe date istorice: nu pretindem că toate cele 61 de zile au fost transmise prin lanțul IoT CP05; acesta e demonstrat separat.

## Rezultate obținute

| Indicator | Fix | Adaptiv |
|---|---:|---:|
| Apă administrată | 161,20 L | 93,60 L |
| Porniri pompă | 31 | 13 |
| Zile cu deficit ET | 0 | 0 |
| Zile sub prag înainte de udare | 0 | 13 |
| Drenaj | 77,67 mm | 10,15 mm |
| Rezervă finală | 14,15 mm | 14,07 mm |

Economie 41,94%, diferență deficit 0 pp; ipoteza este susținută în acest experiment. Adaptivul a coborât sub prag în zilele în care pompa trebuia pornită. Deficitul ET zero nu înseamnă că stresul real al plantelor este zero. Validează pe alte luni și, în cazul unei instalații reale, cu măsurători ale solului/culturii.

Surse: Open-Meteo Historical Weather API, CC BY 4.0. Fișierele originale sunt în date/; URL-urile complete sunt în surse.txt.
