# Waar gaan de uren debat heen

Rekent het sankey van het jaaroverzicht (bipolariteit.org/staat-van-het-parlement/2026/) na: de uren debat in
2026 in drie lagen, van debatvorm via beleidsterrein naar wie er sprak.

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `debatuur-verdeling.csv`: per debat de soort, de debatvorm, het beleidsterrein, de uren en het aandeel
  spreektijd van Kamerleden, bewindslieden en voorzitter. Geen tekst, geen namen van sprekers.

## Criterium

1. Meegeteld worden plenaire debatten, het vragenuur, interpellaties, commissiedebatten (tot 2021 algemene
   overleggen), wetgevingsoverleggen en notaoverleggen, met hun klokduur.
2. De debatvorm volgt uit de soort. Een plenair debat is een tweeminutendebat als het onderwerp eindigt op
   "(CD d.d. ...)", een debat over wetgeving of begroting als het onderwerp een wetsvoorstel, begroting of
   belastingplan noemt, en anders een overig plenair debat.
3. Het beleidsterrein is dat van de Tweede Kamer bij het debat. Namen die voor hetzelfde onderwerp staan, zijn
   samengevoegd. De grootste acht staan apart, de rest staat bij Overig.
4. De uren van een debat zijn verdeeld naar de spreektijd die de microfoons van Debat Direct meten. Bij een
   debat zonder microfoontijden staan de uren bij Niet gemeten.

## Draaien

```
python debatuur.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
```

Nodig: alleen Python 3 (standaardbibliotheek). Schrijft `debatuur.json` met de stromen en toont het aandeel per
spreker.
