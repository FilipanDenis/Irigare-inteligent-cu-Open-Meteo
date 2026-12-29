# Simulare irigare – Sol și pompă virtuală

Continuarea CP05. Folderul trebuie să se afle lângă CP05_irigare (nu în interiorul acestuia).
Nu modificăm baza CP05; citim doar seria de ploaie și ET₀ din ultima rulare SQLite.

## Rulare

```bash
python3 simulare.py
python3 -m unittest -v
```

Nu necesită biblioteci suplimentare. Dacă folderul CP05 se află în altă parte: `python3 simulare.py --cp05 /cale/CP05_irigare`.
Rezultatul complet se salvează în simulare.csv.

## Modelul

Rezerva de apă din sol, exprimată în mm, este un rezervor virtual. Parametrii sunt aleși demonstrativ, nu determinați din măsurători ale solului.

- Suprafață: 1 m².
- Capacitate: 20 mm; inițial 12 mm.
- La fiecare oră adăugăm ploaia, scădem excesul care se scurge și pierderea de apă estimată ET₀ (Kc = 1).
- Dacă rezerva a ajuns la cel mult 8 mm, pompa virtuală o completează până la 15 mm. Debitul presupus este 2 L/min.
- 1 mm de apă pe 1 m² reprezintă 1 litru.
- O observație lipsă sau suspectă oprește simularea cu eroare, nu este convertită în zero.

Modelul nu are încă prognoză de ploaie și nu comandă o pompă fizică. Considerăm udarea instantanee în cadrul pasului orar și nu modelăm infiltrarea detaliată. Nu este AI: decizia este o regulă pe baza bilanțului; modelul ML va fi adăugat separat.

Exemplu de parametri: `python3 simulare.py --suprafata 2 --initial 12 --prag 8 --tinta 15`.
