# examples

Scripts waarmee de cijfers en lijsten van [bipolariteit.org](https://bipolariteit.org) zijn na te rekenen op de
openbare data. Ze lezen alleen de map `jaaroverzicht/` van
[bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data), nooit de privédatabase, en bevatten geen
tekst van de debatten. Elk script draait met [uv](https://docs.astral.sh/uv/),
en de afhankelijkheden (vooral pandas) staan bovenin het script.

## Jaaroverzicht 2026: De staat van het parlement

De scripts staan in `jaaroverzicht-2026/`, per onderdeel van het
[rapport](https://bipolariteit.org/staat-van-het-parlement/2026/):

| Map | Onderdeel van het rapport | Script | Invoer (in `jaaroverzicht/`) |
|---|---|---|---|
| [`opvallend`](jaaroverzicht-2026/opvallend) | Opvallend in 2026 en Uit beeld: de plekken op de plenaire kaart waar veel vaker of veel minder over gesproken is dan verwacht | `pieken.py` | `kaart-beurten.csv.gz`, `kaart-gebieden.json` |
| [`cliches`](jaaroverzicht-2026/cliches) | Populaire en opkomende clichés | `cliches.py` | `cliches-beurten.csv.gz`, `beurten-per-jaar.json` |
| [`woorden`](jaaroverzicht-2026/woorden) | Hip in de Kamer: hoe vaak een woord per jaar viel | `woorden.py`; `verslagen.py`, `opkomend.py` en `visualisatie.py` | `woorden-per-jaar.csv.gz`, `beurten-per-jaar.json`; de verslagen van de Tweede Kamer |
| [`klok`](jaaroverzicht-2026/klok) | Op welke uren wordt er gedebatteerd: het debatuur per uur van de dag, plenair en in commissies | `klok.py` | `debatten-tijden.csv` |
| [`debatuur`](jaaroverzicht-2026/debatuur) | Waar gaan de uren debat heen: debatvorm, beleidsterrein en wie er sprak | `debatuur.py` | `debatuur-verdeling.csv` |
| [`kanten`](jaaroverzicht-2026/kanten) | Hoe bipolair was het debat: noemen partijen bijna altijd voor of bijna altijd tegen | `kanten.py` | `kanten-argumenten.json` |
| [`onderbrekingen`](jaaroverzicht-2026/onderbrekingen) | Wie wordt het meest onderbroken: bewindslieden en Kamerleden, met een fragment per naam | `onderbrekingen.py` | `microfoon-debatten.csv`, `microfoon-gebeurtenissen.csv.gz` |
| [`interrupties`](jaaroverzicht-2026/interrupties) | Wie interrumpeert wie: interrupties tussen Kamerleden van partij naar partij, met de grootste duo's | `interrupties.py` | `microfoon-gebeurtenissen.csv.gz` |
| [`jaarcijfers`](jaaroverzicht-2026/jaarcijfers) | Het jaar in cijfers en Interrupties per jaar: debatten, uren, beurten, sprekers, woorden en interrupties vanaf 2018 | `jaarcijfers.py` | `debatten.csv.gz` |
| [`tijdlijn`](jaaroverzicht-2026/tijdlijn) | De tijdlijn van het jaar: uren debat per week en debatten na middernacht | `tijdlijn.py` | `debatten.csv.gz` |
| [`langste-debatten`](jaaroverzicht-2026/langste-debatten) | Langste debatten | `debatten.py` | `debatten.csv.gz` |

Niet na te rekenen zijn Langste zinnen, Steken onder water en Nieuwe pakkende zinnen: daarvoor is de tekst van de
debatten nodig, die niet openbaar is, en de keuze van de steken en de zinnen is met de hand gemaakt. De momenten van
YouTube onder Buiten de Kamer komen uit cijfers van YouTube en hebben ook geen script.

In elke map legt de `README.md` uit welke data nodig is, hoe de lijst is gekozen en welk deel niet na te rekenen
is. Dat laatste is altijd hetzelfde deel: het zoeken in de tekst van de debatten en het labelen door een
taalmodel gebeurt in de pijplijn van bipolariteit.org, omdat die tekst niet openbaar is. Alles daarna is hier na
te rekenen.

## Draaien

Ga naar de map van een onderdeel en start het script:

```
cd jaaroverzicht-2026/klok
uv run klok.py
```

De data komt standaard van Zenodo, [versie 25686392](https://zenodo.org/records/25686392): die verandert niet meer, dus de
uitkomst blijft dezelfde. Verwijs in een publicatie naar
[10.5281/zenodo.25526433](https://doi.org/10.5281/zenodo.25526433): die DOI geldt voor alle versies en komt uit bij de
nieuwste.

Met `--data` leest een script een andere kopie, een map of een URL, bijvoorbeeld de data zoals de site die nu gebruikt:

```
uv run klok.py --data https://bipolariteit.github.io/bipolariteit-data/jaaroverzicht
```

Elk script schrijft een JSON- of CSV-bestand met de lijsten en toont de eerste regels in de terminal.

## Licentie

De scripts zijn vrije software onder de [GNU GPLv3](LICENSE). De data in
[bipolariteit-data](https://github.com/bipolariteit/bipolariteit-data) valt onder CC BY-SA 4.0.
