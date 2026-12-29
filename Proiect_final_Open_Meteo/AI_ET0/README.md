# AI la EDGE – predicția ET₀ de mâine

Model de învățare automată pentru irigare. Pregătit pentru Google Colab, antrenat și evaluat local și exportat într-un format JSON portabil pentru inferență pe laptop / gateway fără scikit-learn.

## Ce prezice

La sfârșitul zilei D, estimăm ET₀ zilnică pentru D+1 folosind temperatura maximă/minimă, umiditatea, viteza vântului, radiația solară, ploaia și ET₀ din ziua D, istoricul ET₀ din ultimele șapte zile și sezonul. Modelul nu cunoaște vremea observată a zilei D+1. Reperul este ET₀ din arhiva modelată Open-Meteo, nu o măsurare fizică a solului.

## Antrenare

- Date Baia Mare, 2020-01-01–2026-07-31, zi locală Europe/Bucharest.
- 1820 exemple de antrenare (ținte 2020–2024); 365 validare (2025); 212 test (ianuarie–iulie 2026).
- Comparăm Ridge și Random Forest; alegem după MAE pe validare.
- Reantrenăm modelul ales pe antrenare + validare și calculăm MAE/RMSE pe testul nevăzut.
- Baseline: ET₀ mâine = ET₀ azi.

Rezultat pe arhiva inclusă:

| Metodă | MAE (mm/zi) | RMSE (mm/zi) |
|---|---:|---:|
| Regula simplă | 0,4961 | 0,7094 |
| Random Forest | 0,4812 | 0,6387 |

Îmbunătățirea MAE este 3,01%. Modelul nu câștigă în fiecare zi și nu dovedește o economie suplimentară de apă; acel experiment este separat. Comanda pompei rămâne bazată pe bilanțul actual. Predicția este un prototip ce trebuie validat înainte de folosire la decizii. Nu utilizăm încă prognoze meteorologice disponibile în avans.

## Rulare în Google Colab

Încarcă Antrenare_ET0.ipynb în Google Colab și rulează celulele în ordine. Dacă în sesiunea Colab se află meteo_zilnice.json, îl folosește direct; altfel descarcă aceleași date din Open-Meteo. Arhiva poate fi actualizată de serviciu; pentru exact aceleași date încarcă fișierul inclus. Notebook-ul oferă model_et0.json, metrici.json, predictii_test.csv și evaluare_ai.png.

## Test la edge pe Fedora (fără instalări)

Deschide terminalul în AI_ET0:

```bash
python3 edge_ai.py
python3 edge_ai.py --zi 2026-07-01
```

Demonstrația utilizează numai istoricul până la data selectată pentru predicție. Valoarea reală din arhivă se afișează separat după predicție, doar pentru verificare. Modelul exportat în JSON a fost verificat pe 212 exemple: predicțiile coincid cu sklearn în limita erorii numerice.

Pentru antrenare locală (opțional): `python3 -m pip install -r requirements.txt`, apoi `python antreneaza.py`. Nu e necesar pentru inferență. Integrarea propriu-zisă în gateway va urma ca pas separat.

Sursa: Open-Meteo Historical Weather API, CC BY 4.0. Vezi sursa.txt.
