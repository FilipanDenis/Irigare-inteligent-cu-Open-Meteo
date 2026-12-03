# CP04 · Serii de timp și anomalii

**Irigare inteligentă cu Open-Meteo** · Filipan Cristian Denis și Oana Rareș

[Raportul PDF cu capturi și grafice](Raport_CP04.pdf)

În CP03 am trimis citirile la backend și le-am salvat în SQLite. În CP04 verificăm dacă putem avea încredere în ele înainte să le folosim pentru irigare. Testul rulează pe un singur calculator, fără Raspberry Pi, internet sau cont de cloud.

## Cum rulezi

Deschide un terminal în folderul `CP04_irigare`. Ai nevoie doar de Python 3 cu SQLite, fără pachete de instalat pentru cele două comenzi.

1. Rulează `python3 demo.py`. Programul pornește și oprește automat cei trei senzori, gateway-ul și backend-ul pentru fiecare scenariu.
2. Rulează `python3 verifica.py`. Vezi diferențele orare pentru ET₀ și verificarea ultimei rulări.

Fiecare test creează un dosar nou în `rulari/` cu jurnalele și bazele `normal.db` și `anomalii.db`. Pentru o rulare mai veche, indică dosarul ca argument la `verifica.py`.

## Ce comparăm

Cele trei serii sunt temperatura aerului (°C), ploaia (mm) și evapotranspirația de referință, ET₀ (mm). Folosim 24 de ore din `date_sintetice.csv`, aceeași zi ca în CP03. Ora din mesaj este ora simulată. Datele nu provin dintr-o descărcare Open-Meteo.

| Scenariu | Mesaje de la senzori | Rânduri în SQLite | Alerte |
|---|---:|---:|---:|
| Normal: valorile originale | 72 | 72 | 0 |
| Cu anomalii: trei erori introduse la trimitere | 71 | 72 | 3 |

## Cine găsește erorile?

- **Gateway (edge), temperatură:** la 12:00 apar 48,5 °C între 27 °C și 29 °C. Marcăm `SPIKE` dacă valoarea diferă cu peste 8 °C de ambii vecini, iar vecinii diferă cu cel mult 4 °C între ei. Avem nevoie de ora următoare pentru confirmare. Păstrăm valoarea originală.
- **Gateway (edge), ploaie:** după 15:00 sosește 17:00. Pentru 16:00 trimitem un rând `LIPSA` cu valoare `NULL`. Astfel știm că nu avem o citire, în loc să presupunem că nu a plouat. Regula pentru ore lipsă se aplică tuturor celor trei serii.
- **Backend (cloud simulat local), ET₀:** pentru fiecare oră calculăm *valoare primită minus valoare de referință din CSV*. Căutăm șase abateri orare consecutive, strict crescătoare sau strict descrescătoare, cu o diferență de cel puțin 0,08 mm între prima și ultima. O oră fără valoare validă întrerupe seria. Semnalul rămâne activ de la 20:00 la 23:00; anunțăm o singură dată începutul episodului.

Pragurile sunt alese pentru simulare. Regula de spike nu clasifică punctele fără ambii vecini. Gateway-ul presupune câte o conexiune cu mesaje în ordine pentru fiecare senzor; închiderea ei încheie ziua. Dacă un senzor nu trimite nimic, testul eșuează la verificare. Pentru date reale, detectarea driftului ar necesita un reper independent.

## Fișiere

| Fișier | Rol |
|---|---|
| `date.py`, `date_sintetice.csv` | Orele, unitățile și ziua de referință |
| `senzor.py` | Trimite datele originale sau modificate |
| `gateway.py` | Primește prin TCP pe portul 5054, verifică seria și trimite prin HTTP |
| `backend.py` | Primește pe portul 8304, citește istoricul ET₀ și scrie în tabelul `citiri` |
| `demo.py`, `verifica.py` | Rulează cele două scenarii și verifică valorile, orele și marcajele din SQLite |

Orele erorilor sunt stabilite în simulare și în verificarea rezultatului. Gateway-ul și backend-ul aplică regulile de mai sus fără să știe la ce oră s-a introdus o eroare.

Capturile din raport arată ieșirea celor două comenzi în [fereastra de consolă](capturi/consola.py). Aceasta este opțională și folosește PyQt5. Dacă ai deja PyQt5, poți deschide fereastra cu `python3 capturi/consola.py demo`, apoi cu `python3 capturi/consola.py verifica`. În terminal vezi aceleași rezultate.
