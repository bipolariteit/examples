# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "Populaire clichés" en "Opkomende clichés" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (cliches-beurten.csv.gz en beurten-per-jaar.json uit bipolariteit-data, map
`jaaroverzicht/`), nooit de privédatabase en geen tekst. Per cliché telt het aantal beurten per jaar; de lijsten
volgen uit de drempels hieronder.

- Populair: de clichés met de meeste beurten in het jaar.
- Opkomend: clichés die in het jaar vaker voorkomen dan gebruikelijk, gerekend in beurten per 10.000 beurten van
  dat jaar. Gebruikelijk is het gemiddelde over de basisjaren (2018 tot het jaar vóór het overzicht).

Gebruik:
    uv run cliches.py --year 2026 --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run cliches.py --year 2026
"""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

# Dezelfde drempels als config/top10-year.toml, sectie [cliches], in de pijplijn van bipolariteit.org.
FIRST_BASE_YEAR = 2018
MIN_IN_YEAR = 8
MIN_TOTAL = 20
MIN_RISING = 10
MIN_RATIO = 1.5
POPULAR = 10
RISING = 10
NOTE = (
    "Clichés en slogans zijn gekozen uit de fragmenten van de onderzochte onderwerpen. "
    "De aantallen tellen de beurten in alle debatten van de Tweede Kamer."
)
SLOGANS = {"een nexit", "grenzen dicht", "nederland is vol"}

logger = logging.getLogger(__name__)


def load(source):
    """(beurten per cliché (rij) en jaar (kolom), beurten in totaal per jaar)."""
    base = source.rstrip("/")
    rows = pd.read_csv(f"{base}/cliches-beurten.csv.gz", dtype=str)
    # Eén regel in het bestand is één beurt met een cliché; de kruistabel telt ze per cliché en jaar.
    usage = pd.crosstab(rows["cliche"], rows["datum"].str[:4])
    turns = pd.read_json(f"{base}/beurten-per-jaar.json", typ="series", convert_axes=False)
    return usage, turns


def build(usage, turns, year):
    base = [str(y) for y in range(FIRST_BASE_YEAR, year)]
    in_year = usage[str(year)]
    # Alleen clichés die in het jaar zelf en over alle jaren vaak genoeg voorkomen.
    selected = usage[(in_year >= MIN_IN_YEAR) & (usage.sum(axis=1) >= MIN_TOTAL)]
    # Beurten waarin het cliché staat per 10.000 beurten van dat jaar.
    rates = selected / turns[selected.columns] * 10000
    items = []
    for cliche, counts in selected.iterrows():
        seen = counts[counts > 0]
        # Gebruikelijk: het gemiddelde tempo over de basisjaren; een jaar zonder het cliché telt als nul.
        usual = sum(rates.loc[cliche].reindex(base, fill_value=0).tolist()) / len(base)
        current = float(rates.at[cliche, str(year)])
        items.append(
            {
                "cliche": cliche,
                "soort": "leus" if cliche in SLOGANS else "uitdrukking",
                "beurten_jaar": int(counts[str(year)]),
                "per_jaar": {y: int(n) for y, n in seen.items()},
                "per_10000": {y: round(float(rates.at[cliche, y]), 2) for y in seen.index},
                "gebruikelijk_per_10000": round(usual, 2),
                "verhouding": round(current / usual, 2) if usual else None,
            }
        )
    items.sort(key=lambda item: (-item["beurten_jaar"], item["cliche"]))
    # Opkomend: duidelijk vaker dan gebruikelijk. Zonder eerdere jaren is er geen verhouding en staat het bovenaan.
    rising = [
        item
        for item in items
        if item["beurten_jaar"] >= MIN_RISING and (item["verhouding"] is None or item["verhouding"] >= MIN_RATIO)
    ]
    rising.sort(key=lambda item: (-(item["verhouding"] or float("inf")), item["cliche"]))
    return {
        "jaar": year,
        "noot": NOTE,
        "populair": [item["cliche"] for item in items[:POPULAR]],
        "opkomend": [item["cliche"] for item in rising[:RISING]],
        "cliches": items,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, default=2026, help="kalenderjaar (default 2026)")
    parser.add_argument(
        "--data",
        default=DATA_URL,
        help="map of URL met de bestanden van bipolariteit-data; standaard de versie op Zenodo",
    )
    parser.add_argument("--out", type=Path, default=Path("cliches.json"), help="uitvoerbestand")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = build(*load(args.data), args.year)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    by_name = {item["cliche"]: item for item in result["cliches"]}
    logger.info("Populair in %s", args.year)
    for name in result["populair"]:
        logger.info("  %4d  %s", by_name[name]["beurten_jaar"], name)
    logger.info("Opkomend in %s", args.year)
    for name in result["opkomend"]:
        item = by_name[name]
        ratio = "nieuw" if item["verhouding"] is None else f"{item['verhouding']}x"
        logger.info("  %6s  %4d  %s", ratio, item["beurten_jaar"], name)


if __name__ == "__main__":
    main()
