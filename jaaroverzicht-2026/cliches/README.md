# Populaire en opkomende clichés in 2026

Rekent de twee lijsten van het jaaroverzicht (bipolariteit.org/top-10/) na: de uitdrukkingen die in de Tweede
Kamer het vaakst terugkomen, en de uitdrukkingen die in 2026 vaker voorkomen dan gebruikelijk.

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `cliches-beurten.csv.gz`: per beurt waarin een cliché voorkomt de datum, het debat (`debat`, de sleutel van
  `/debatten/<debat>/`) en het cliché. Geen tekst, geen spreker en geen partij. Alleen de clichés van de lijst.
- `beurten-per-jaar.json`: het aantal beurten per jaar (Tweede Kamer, zonder voorzitter), de noemer voor de
  frequentie.
  Dit zijn alle beurten van de Tweede Kamer, ook buiten de debatten (bijvoorbeeld de regeling van werkzaamheden en
  de stemmingen). Het jaar in cijfers telt alleen de debatten en komt daardoor lager uit: 114.919 tegen 123.406 in 2026.

## Hoe de clichés zijn gekozen

Een cliché is een fragment van 2 tot 6 woorden dat in 2026 als slogan (tag `Stijl-Slogan`) is gelabeld en dat
minstens 8 keer in 2026 en 20 keer in alle jaren samen in een beurt voorkomt. Het labelen is gedaan door een
taalmodel. Gewone woordgroepen die geen cliché zijn ("naar nul", "keihard nodig") zijn met de hand weggelaten
en een paar schrijfvarianten zijn samengevoegd (zie `config/top10-year.toml` in de pijplijn). De politieke leuzen
("een nexit", "grenzen dicht", "nederland is vol") staan in de lijst, gemarkeerd als `leus`.

De clichés zijn dus gekozen uit de fragmenten van de onderzochte onderwerpen; de aantallen tellen de beurten in
alle debatten van de Tweede Kamer. Dat staat ook als kleine letters bij de lijsten op de site.

Het zoeken van de woorden in de volledige tekst gebeurt in de pijplijn. Dat deel is hier niet na te rekenen,
omdat de tekst niet in de openbare data zit. Alles daarna wel: de aantallen per jaar, de frequenties en de lijsten.

## Criterium

1. Het aantal beurten per jaar waarin de woorden letterlijk staan. Een beurt telt één keer per cliché. Een
   parafrase of andere schrijfwijze telt niet mee.
2. Populair: de 10 clichés met de meeste beurten in 2026.
3. Opkomend: minstens 10 beurten in 2026 en minstens 1,5 keer de gebruikelijke frequentie. De frequentie is het
   aantal beurten per 10.000 beurten van dat jaar, zodat een jaar met meer debatten niet als opkomst telt.
   Gebruikelijk is het gemiddelde over de jaren 2018 tot en met 2025. Eerdere jaren hebben te weinig beurten.
   Een cliché zonder gebruik in die jaren heet "nieuw". Van de opkomende clichés komen de 10 met de hoogste
   verhouding in de lijst.

## Draaien

```
uv run cliches.py --year 2026
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script. Schrijft `cliches.json` en toont de twee lijsten.
