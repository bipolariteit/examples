# De tijdlijn van het jaar

Rekent de uren debat per week na van het jaaroverzicht (bipolariteit.org/staat-van-het-parlement/2026/), met het
aantal debatten en het aantal dat na middernacht eindigde.

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `debatten.csv.gz`: per debat vanaf 2018 de soort, het onderwerp, het begin en het einde, of er een verslag is, en
  bij een verslag het aantal beurten, interrupties en woorden en wie er sprak (als nummer, zonder naam). Geen tekst.

## Criterium

1. Dezelfde debatvormen als in het jaar in cijfers, met of zonder verslag.
2. Een debat telt met zijn hele klokduur in de ISO-week waarin het begon.

De verdeling van de weken over de gebieden van de plenaire kaart en de recessen zijn hier niet na te rekenen.

## Draaien

```
uv run tijdlijn.py
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script. Schrijft `tijdlijn.json` en toont de drukste week.
