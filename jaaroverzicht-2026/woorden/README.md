# Hip in de Kamer

De cijfers van het onderdeel "Hip in de Kamer" van
[De staat van het parlement 2026](https://bipolariteit.org/staat-van-het-parlement/2026/).

```
uv run woorden.py
```

De data komt standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het script een andere kopie.

## Data

- `woorden-per-jaar.csv.gz`: per woord het aantal beurten per jaar vanaf 2018, voor elk woord met minstens 20
  beurten over alle jaren. Zonder tekst en zonder spreker.
- `beurten-per-jaar.json`: het totaal aantal beurten per jaar.

Een beurt is één keer aan het woord zijn, zonder de voorzitter. Een woord telt per beurt één keer en alleen als het
letterlijk zo geschreven is; "modelwerkelijkheid" telt mee onder "modellenwerkelijkheid".

## De opkomende woorden opnieuw tellen uit de verslagen

De volle lijst van opkomende woorden is na te tellen uit de verslagen zelf, die de Tweede Kamer openbaar maakt:

```
uv run verslagen.py --out verslagen
uv run opkomend.py --verslagen verslagen --year 2026
uv run visualisatie.py --data opkomend-2026.csv
```

Geteld zijn alle vergaderingen van de Tweede Kamer met een verslag, plenair en in commissies: vooral
plenaire debatten, commissiedebatten, wetgevings- en notaoverleggen, het vragenuur en de regeling van werkzaamheden,
en verder onder meer stemmingen, rondetafelgesprekken en technische briefings. De voorzitter telt niet mee.

`verslagen.py` haalt met Scrapy per vergadering vanaf 2018 de meest afgewerkte versie van het verslag op. Dat zijn
enkele duizenden bestanden en enkele gigabytes. `opkomend.py` telt daarna en schrijft `opkomend-2026.csv`. `visualisatie.py` tekent daaruit
met pandas en seaborn de afbeelding `top100.png`.

Een woord is opkomend als het in het jaar, per 10.000 beurten, minstens drie keer zo vaak viel als gemiddeld in
2018 tot en met het jaar ervoor, in minstens 25 beurten. Per woord staat erbij hoeveel sprekers het gebruikten. Namen zijn
weggelaten: woorden die meestal met een hoofdletter midden in een zin staan, en een korte lijst die met de hand is
ingedeeld (`NAMES` in `opkomend.py`). Verbuigingen en meervouden tellen apart.

Het aantal sprekers kan een of twee hoger uitvallen dan bij ons, omdat een naam niet altijd gelijk geschreven is.
Verslagen worden na publicatie nog gecorrigeerd, dus later ophalen kan kleine verschillen geven. Het ophalen is getest
met een week aan verslagen, het tellen met de verslagen vanaf 2018 die al eerder waren opgehaald.

De lettertypen in `fonts/` zijn Archivo en Literata, onder de SIL Open Font License (zie de OFL-bestanden daar).

## Verdwenen woorden

```
uv run opkomend.py --verslagen verslagen --year 2026 --verdwenen
uv run --with playwright playwright install chromium   # eenmalig
uv run plaat.py --data verdwenen-2026.csv
```

Een woord is verdwenen als het in het jaar, per 10.000 beurten, hoogstens een derde zo vaak viel als gemiddeld in
2018 tot en met het jaar ervoor, terwijl dat gemiddelde goed is voor minstens 25 beurten in het jaar. De volgorde is
die van het grootste tekort in beurten. Namen zijn op dezelfde manier weggelaten als bij de opkomende woorden. De vijf woorden met een lijn in de
afbeelding zijn met de hand gekozen (`SELECTION` in `plaat.py`). De afbeelding toont de top 90 en apart de top 10 van coronawoorden
(`CORONA` en `CORONA_PARTS` in `plaat.py`, met de hand ingedeeld).

## Met de hand

De vijf woorden in het rapport zijn met de hand uit deze lijst gekozen. Ook het gebruik van "modellenwerkelijkheid" in
2015 is met de hand opgezocht, in een verslag van de Tweede Kamer.
