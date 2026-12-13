"""
Narekenen van "Populaire clichés" en "Opkomende clichés" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (cliches-beurten.csv.gz en beurten-per-jaar.json uit bipolariteit-data, map
`jaaroverzicht/`), nooit de privédatabase en geen tekst. Per cliché telt het aantal beurten per jaar; de lijsten
volgen uit de drempels hieronder.

- Populair: de clichés met de meeste beurten in het jaar.
- Opkomend: clichés die in het jaar vaker voorkomen dan gebruikelijk, gerekend in beurten per 10.000 beurten van
  dat jaar. Gebruikelijk is het gemiddelde over de basisjaren (2018 tot het jaar vóór het overzicht).

Gebruik:
    python cliches.py --year 2026 --data ../../../data/export/gepubliceerd/jaaroverzicht
    python cliches.py --year 2026 --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
"""

import argparse
import csv
import gzip
import io
import json
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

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


def read(source, name):
    """De bytes van een bestand in een map of onder een URL."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            return response.read()
    return (Path(source) / name).read_bytes()


def load(source):
    """({cliché: {jaar: beurten}}, {jaar: beurten in totaal})."""
    text = gzip.decompress(read(source, "cliches-beurten.csv.gz")).decode("utf-8")
    usage = defaultdict(Counter)
    for row in csv.DictReader(io.StringIO(text)):
        usage[row["cliche"]][row["datum"][:4]] += 1
    return usage, json.loads(read(source, "beurten-per-jaar.json"))


def rate(count, turns):
    """Beurten waarin het cliché staat per 10.000 beurten."""
    return count / turns * 10000 if turns else 0.0


def build(usage, turns, year):
    items = []
    base = [str(y) for y in range(FIRST_BASE_YEAR, year)]
    for cliche, counts in usage.items():
        in_year = counts.get(str(year), 0)
        if in_year < MIN_IN_YEAR or sum(counts.values()) < MIN_TOTAL:
            continue
        usual = sum(rate(counts.get(y, 0), turns[y]) for y in base) / len(base)
        current = rate(in_year, turns[str(year)])
        items.append(
            {
                "cliche": cliche,
                "soort": "leus" if cliche in SLOGANS else "uitdrukking",
                "beurten_jaar": in_year,
                "per_jaar": {y: counts[y] for y in sorted(counts)},
                "per_10000": {y: round(rate(counts[y], turns[y]), 2) for y in sorted(counts)},
                "gebruikelijk_per_10000": round(usual, 2),
                "verhouding": round(current / usual, 2) if usual else None,
            }
        )
    items.sort(key=lambda item: (-item["beurten_jaar"], item["cliche"]))
    rising = sorted(
        (
            item
            for item in items
            if item["beurten_jaar"] >= MIN_RISING and (item["verhouding"] is None or item["verhouding"] >= MIN_RATIO)
        ),
        key=lambda item: (-(item["verhouding"] or float("inf")), item["cliche"]),
    )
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
    parser.add_argument("--data", required=True, help="map of URL met de bestanden van bipolariteit-data")
    parser.add_argument("--out", type=Path, default=Path("cliches.json"), help="uitvoerbestand")
    args = parser.parse_args()
    usage, turns = load(args.data)
    result = build(usage, turns, args.year)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    by_name = {item["cliche"]: item for item in result["cliches"]}
    print(f"Populair in {args.year}")
    for name in result["populair"]:
        print(f"  {by_name[name]['beurten_jaar']:4}  {name}")
    print(f"Opkomend in {args.year}")
    for name in result["opkomend"]:
        item = by_name[name]
        ratio = "nieuw" if item["verhouding"] is None else f"{item['verhouding']}x"
        print(f"  {ratio:>6}  {item['beurten_jaar']:4}  {name}")


if __name__ == "__main__":
    main()
