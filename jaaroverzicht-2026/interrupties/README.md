# Wie interrumpeert wie

De cijfers van het onderdeel "Wie interrumpeert wie" van
[De staat van het parlement 2026](https://bipolariteit.org/staat-van-het-parlement/2026/).

```
uv run interrupties.py
```

De data komt standaard van [Zenodo](https://zenodo.org/records/25686392); met `--data <map of URL>` leest het script een andere kopie.

## Data

- `microfoon-gebeurtenissen.csv.gz`: de microfoontijdlijn van Debat Direct per debat, zonder tekst.

Een interruptie telt bij degene die op dat moment het woord heeft. Alleen interrupties tussen Kamerleden tellen mee;
bewindspersonen worden vooral onderbroken en onderbreken zelf niet.
