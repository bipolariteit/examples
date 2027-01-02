# Wie wordt het meest onderbroken

Rekent de kaart "Wie wordt het meest onderbroken" van het jaaroverzicht
(bipolariteit.org/staat-van-het-parlement/2026/) na: hoe vaak bewindslieden en Kamerleden werden onderbroken,
uitgedrukt als "om de zoveel seconden", en bij elke naam een fragment: het drukste moment van vijf minuten (bij wie het vaakst werd onderbroken) of de langste beurt aan één stuk zonder interrupties (bij wie het minst werd onderbroken).

## Data

Map `jaaroverzicht/` van [bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data):

- `microfoon-debatten.csv`: per debat van 2026 (plenair, vragenuur, interpellatie, commissiedebat,
  wetgevingsoverleg, notaoverleg) de datum, soort, onderwerp en het begin van de video.
- `microfoon-gebeurtenissen.csv.gz`: de microfoontijdlijn van Debat Direct: per gebeurtenis het tijdstip, het
  type (`speaker`, `interrupter`, `chairman`, `suspended`, ...) en bij een bewindspersoon of Kamerlid de naam,
  rol, partij en functie. Geen tekst.

## Criterium

1. Een beurt duurt tot de volgende gebeurtenis (volgende spreker, interruptie of voorzitter), hooguit drie uur.
2. Een interruptie telt bij degene die op dat moment het woord heeft. Een pauze of nieuw debatdeel wist wie het
   woord had.
3. Spreektijd is alleen de tijd van eigen beurten; wie zelf interrumpeert bouwt er geen mee op. Die spreektijd gedeeld door het aantal interrupties geeft het aantal seconden tussen twee interrupties.
4. Per naam samengeteld, want één persoon kan meer persoons-id's hebben (bij een andere functie).
5. Bewindslieden (minister of staatssecretaris) met minder dan 10 uur aan het woord vallen af en staan in
   `uitvallers`. Bij de Kamerleden geldt 3 uur.
6. Het drukste moment is het venster van vijf minuten met de meeste interrupties; de link begint 15 seconden eerder. De langste beurt loopt van het begin van een beurt tot de volgende gebeurtenis.
7. De tijden komen uit de microfoontijdlijn en zijn dus een schatting: een beurt kan korter of langer zijn dan
   de tijd tot de volgende gebeurtenis.

## Draaien

```
uv run onderbrekingen.py
```

Het script haalt de data standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het een andere kopie.

Nodig: [uv](https://docs.astral.sh/uv/); de afhankelijkheden staan bovenin het script. Schrijft `onderbrekingen.json` en toont de eerste van elke lijst.
