# CP04 – Verificarea datelor de la senzori

Irigare inteligentă cu Open-Meteo · Filipan Cristian Denis și Oana Rareș

La CP03 am urmărit dacă ajung toate citirile în SQLite. Acum am verificat și ce se întâmplă când una lipsește sau când valorile sunt greșite. Am folosit aceleași 24 de ore de date simulate, fără senzori fizici și fără să descărcăm date meteo.

[Raport cu explicații și grafice](Raport_CP04.pdf) · [Captura cu alertele](capturi/01_demo.png) · [Verificarea în SQLite](capturi/02_verifica.png)

## Rulare

Din folderul `CP04_irigare`, în terminal:

```sh
python3 demo.py
python3 verifica.py
```

Prima comandă pornește cei trei senzori, gateway-ul și backend-ul. Rulează testul normal, apoi testul cu erori. A doua comandă verifică bazele SQLite din ultima rulare și afișează abaterile pentru ET₀. Rezultatele rămân în `rulari/`. Pentru aceste comenzi e suficient Python 3 cu SQLite.

## Ce am obținut

În testul normal au ajuns toate cele 72 de citiri și nu a apărut nicio alertă. În al doilea test au apărut trei:

| Ora simulată | Unde | Ce s-a întâmplat |
|---|---|---|
| 12:00 | Gateway (edge) | Temperatura a sărit la 48,5 °C. Citirea următoare, de 29 °C, a confirmat că saltul era izolat (*spike*). |
| 16:00 | Gateway (edge) | A lipsit mesajul de ploaie. În SQLite apare `NULL`. Zero ar fi însemnat că nu a plouat. |
| 20:00 | Backend (cloud simulat local) | Abaterea evapotranspirației de referință (ET₀) a crescut treptat până la +0,10 mm. Aici apare prima alertă de *drift*. |

În a doua captură, la 20:00 și 21:00 am primit aceeași valoare, 0,15 mm. Abaterea a crescut totuși, fiindcă reperul a scăzut. De asta comparăm fiecare citire cu reperul **aceleiași ore**.

## Unde sunt regulile

- [senzor.py](senzor.py) citește [datele de test](date_sintetice.csv) și introduce erorile doar în al doilea scenariu.
- [gateway.py](gateway.py) verifică orele lipsă și salturile de temperatură. Pentru un salt are nevoie de ambele citiri vecine.
- [backend.py](backend.py) salvează citirile și caută drift pe șase ore consecutive. O citire lipsă întrerupe seria.

Pragurile sunt orientative. În simulare avem seria originală ca reper; în teren ne-ar trebui o sursă independentă de comparație.
