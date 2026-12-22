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
python tijdlijn.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
```

Nodig: alleen Python 3 (standaardbibliotheek). Schrijft `tijdlijn.json` en toont de drukste week.
