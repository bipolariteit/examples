# Opvallend in 2026 en Uit beeld

Rekent de twee lijsten van het jaaroverzicht (bipolariteit.org/top-10/) na: de plekken op de plenaire
kaart waar in het jaar veel vaker (opvallend) of veel minder vaak (uit beeld) over gesproken is dan op
grond van alle jaren te verwachten was.

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `kaart-beurten.csv.gz`: per beurt de datum, de plek (x, y) op de plenaire kaart en het gebied per niveau
  (`niveau0` tot `niveau4`, daarna `niveau5` voor de getekende gebieden; -1 is geen gebied). Geen tekst.
  Alleen beurten die in een lijst kunnen komen: geen ruis, procedure of debatvorm. Beurten van 2026 die nog
  niet op de kaart stonden zijn op hun betekenis erbij geplaatst, tot en met 2 november 2026.
- `kaart-gebieden.json`: naam en bovengebied per gebied.

## Criterium

1. Per kaartcel de dichtheid van de beurten in het jaar min het aandeel van het jaar maal de dichtheid van
   alle beurten (zacht gemaakt met een Gauss, sigma 4 cellen op een raster van 600 bij 600).
2. De grootste lokale maxima zijn de pieken (uit beeld: de grootste lokale minima).
3. Een piek heet naar het diepste gebied dat minstens de helft draagt van de grootste afwijking rond de piek.

## Draaien

```
uv run pieken.py --year 2026
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script. Schrijft `pieken.json`, `kaart-opvallend.png` en `kaart-uit-beeld.png`.

De aantallen kunnen een of twee beurten afwijken van de site, omdat de plekken in het bestand op drie
decimalen zijn afgerond. De namen en de volgorde zijn gelijk.
