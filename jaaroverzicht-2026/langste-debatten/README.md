# Langste debatten

Rekent de lijst met langste debatten na van het jaaroverzicht (bipolariteit.org/staat-van-het-parlement/2026/).

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `debatten.csv.gz`: per debat vanaf 2018 de soort, het onderwerp, het begin en het einde, of er een verslag is, en
  bij een verslag het aantal beurten, interrupties en woorden en wie er sprak (als nummer, zonder naam). Geen tekst.

## Criterium

1. Dezelfde debatvormen als in het jaar in cijfers.
2. Delen van hetzelfde onderwerp en dezelfde soort tellen samen als elk deel binnen zeven dagen na het vorige begint.
3. Begrotingen, beschouwingen, formatiedebatten en het vragenuur doen niet mee: dat zijn vormen, geen onderwerpen.

## Draaien

```
uv run debatten.py
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script. Schrijft `debatten.json` en toont de tien langste debatten.
