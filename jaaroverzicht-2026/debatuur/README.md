# Waar gaan de uren debat heen

Rekent het sankey van het jaaroverzicht (bipolariteit.org/staat-van-het-parlement/2026/) na: de uren debat in
2026 in vier lagen, van debatvorm via termijn en wie er sprak naar beleidsterrein.

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `debatuur-verdeling.csv`: per debat, of per termijn bij een plenair debat, de soort, de debatvorm, de termijn,
  het beleidsterrein, de uren en het aandeel spreektijd van Kamerleden, bewindslieden en voorzitter. Geen tekst, geen namen van sprekers.

## Criterium

1. Meegeteld worden plenaire debatten, het vragenuur, interpellaties, commissiedebatten (tot 2021 algemene
   overleggen), wetgevingsoverleggen en notaoverleggen, met hun klokduur.
2. De debatvorm volgt uit de soort. Een plenair debat is een tweeminutendebat als het onderwerp eindigt op
   "(CD d.d. ...)", een debat over wetgeving of begroting als het onderwerp een wetsvoorstel, begroting of
   belastingplan noemt, en anders een overig plenair debat.
3. Een plenair debat of interpellatie met termijnen in het verslag (inbreng van de Kamer en antwoord van het
   kabinet, eerste, tweede en latere termijn) is verdeeld in zijn termijnen; wat buiten de termijnen valt, zoals
   een schorsing, staat bij Buiten de termijnen. Overige debatten staan bij Geen termijnen.
4. Het beleidsterrein is dat van de Tweede Kamer bij het debat. Namen die voor hetzelfde onderwerp staan, zijn
   samengevoegd. Elk terrein heeft een eigen knoop; Overig bevat alleen debatten die de Kamer zelf zo labelt.
5. De uren van een debat, of van een termijn, zijn verdeeld naar de spreektijd die de microfoons van Debat Direct meten. Bij een
   debat zonder microfoontijden staan de uren bij Niet gemeten.

## Draaien

```
uv run debatuur.py
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script. Schrijft `debatuur.json` met de stromen en toont het aandeel per
spreker.
