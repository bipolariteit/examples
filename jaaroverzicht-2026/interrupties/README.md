# Wie interrumpeert wie

De cijfers van het onderdeel "Wie interrumpeert wie" van
[De staat van het parlement 2026](https://bipolariteit.org/staat-van-het-parlement/2026/).

```
python interrupties.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
```

## Data

- `microfoon-gebeurtenissen.csv.gz`: de microfoontijdlijn van Debat Direct per debat, zonder tekst.

Een interruptie telt bij degene die op dat moment het woord heeft. Alleen interrupties tussen Kamerleden tellen mee;
bewindspersonen worden vooral onderbroken en onderbreken zelf niet.
