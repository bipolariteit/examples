# Op welke uren wordt er gedebatteerd

Rekent de klok van het jaaroverzicht (bipolariteit.org/staat-van-het-parlement/2026/) na: het aantal uren debat
per uur van de dag in 2026, plenair en in commissies.

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `debatten-tijden.csv`: per debat van het jaar de soort, het begin en het einde. Geen tekst, geen sprekers.

## Criterium

1. Meegeteld worden plenaire debatten, het vragenuur, interpellaties, commissiedebatten (tot 2021 algemene
   overleggen), wetgevingsoverleggen en notaoverleggen. Rondetafelgesprekken, hoorzittingen en technische
   briefings niet.
2. Een debat telt voor elk uur waarin het liep, naar het deel van dat uur dat het duurde. Een debat over
   middernacht telt ook bij de uren na middernacht.
3. Plenair is alles uit plenaire zaal (plenair debat, vragenuur, interpellatie); de rest is commissie.

## Draaien

```
uv run klok.py
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script. Schrijft `klok.json` en toont de totalen en het drukste uur.
