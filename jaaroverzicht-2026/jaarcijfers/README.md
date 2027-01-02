# Het jaar in cijfers en interrupties per jaar

Rekent de cijfers per jaar na van het jaaroverzicht (bipolariteit.org/staat-van-het-parlement/2026/): debatten, uren,
beurten, sprekers, woorden, interrupties en de gemiddelde lengte van een beurt, vanaf 2018, en het debat met de meeste
interrupties per minuut.

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `debatten.csv.gz`: per debat vanaf 2018 de soort, het onderwerp, het begin en het einde, of er een verslag is, en
  bij een verslag het aantal beurten, interrupties en woorden en wie er sprak (als nummer, zonder naam). Geen tekst.

## Criterium

1. Meegeteld worden plenaire debatten, het vragenuur, interpellaties, commissiedebatten (tot 2021 algemene
   overleggen), wetgevingsoverleggen en notaoverleggen waarvan een verslag bestaat.
2. Beurten van de voorzitter tellen niet mee. Een interruptie is een beurt van iemand die een spreker onderbreekt.
3. Het hoogste tempo telt alleen debatten van minstens een uur, van begin tot eind (schorsingen inbegrepen).

## Draaien

```
uv run jaarcijfers.py
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script. Schrijft `jaarcijfers.json` en toont de cijfers per jaar.
