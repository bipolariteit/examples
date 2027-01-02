# Hoe bipolair was het debat

Rekent de bevinding over de kanten na (bipolariteit.org/staat-van-het-parlement/2026/): bij welk deel van de
combinaties van partij en onderwerp een partij bijna altijd voor of bijna altijd tegen noemde.

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `kanten-argumenten.json`: per onderzocht onderwerp en partij het aantal argumenten voor, tegen en zonder duidelijk standpunt in 2026, met de
  regel (`kanten_regels`) waarmee de kant volgt. Geen tekst.

## Criterium

1. Een partij staat bij een onderwerp in het bestand met minstens 10 argumenten (bij abortus 3), ook die zonder duidelijk standpunt.
2. Staat minstens twee derde van die argumenten aan één kant, dan noemt de partij bijna altijd die kant (voor of
   tegen). Anders noemt de partij beide kanten.
3. Het labelen van een argument als voor of tegen is gedaan door een taalmodel in de pijplijn. Dat deel is hier
   niet na te rekenen, omdat de tekst niet in de openbare data zit. Alles daarna wel.

## Draaien

```
uv run kanten.py
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script.
