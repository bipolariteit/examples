# Hip in de Kamer

De cijfers van het onderdeel "Hip in de Kamer" van
[De staat van het parlement 2026](https://bipolariteit.org/staat-van-het-parlement/2026/).

```
uv run woorden.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
```

## Data

- `woorden-per-jaar.csv.gz`: per woord het aantal beurten per jaar vanaf 2018, voor elk woord met minstens 20
  beurten over alle jaren. Zonder tekst en zonder spreker.
- `beurten-per-jaar.json`: het totaal aantal beurten per jaar.

Een beurt is één keer aan het woord zijn, zonder de voorzitter. Een woord telt per beurt één keer en alleen als het
letterlijk zo geschreven is; "modelwerkelijkheid" telt mee onder "modellenwerkelijkheid".

## Niet na te rekenen

Het tellen in de tekst van de verslagen gebeurt in de pijplijn van bipolariteit.org, omdat die tekst niet openbaar
is. De keuze van de vijf woorden is supervised gemaakt, en de toelichtingen zijn door een taalmodel geschreven. Het
gebruik van "modellenwerkelijkheid" in 2015 is met de hand gevonden in het verslag van de Tweede Kamer.
