"""
Narekenen van "Hip in de Kamer" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (woorden-per-jaar.csv.gz en beurten-per-jaar.json uit bipolariteit-data, map
`jaaroverzicht/`), nooit de privédatabase en geen tekst. Per woord telt het aantal beurten per jaar waarin het staat,
ook per 10.000 beurten van dat jaar. Met --woord is elk ander woord na te slaan.

Gebruik:
    python woorden.py --year 2026 --data ../../../data/export/gepubliceerd/jaaroverzicht
    python woorden.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht --woord datacenter
"""

import argparse
import csv
import gzip
import io
import json
import urllib.request
from pathlib import Path

# De woorden van het rapport: config/top10-year.toml, sectie [hip], in de pijplijn van bipolariteit.org.
REPORT_WORDS = ["modellenwerkelijkheid", "vraagcreatie", "hyperfocus", "netbewust", "middenmachten"]
FIRST_BASE_YEAR = 2018


def read(source, name):
    """De bytes van een bestand in een map of onder een URL."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            return response.read()
    return (Path(source) / name).read_bytes()


def load(source):
    """({woord: {jaar: beurten}}, {jaar: beurten in totaal})."""
    text = gzip.decompress(read(source, "woorden-per-jaar.csv.gz")).decode("utf-8")
    usage = {row.pop("woord"): row for row in csv.DictReader(io.StringIO(text))}
    return usage, json.loads(read(source, "beurten-per-jaar.json"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, default=2026, help="kalenderjaar (default 2026)")
    parser.add_argument("--data", required=True, help="map of URL met de bestanden van bipolariteit-data")
    parser.add_argument("--woord", action="append", help="ander woord om na te slaan; mag vaker")
    args = parser.parse_args()
    usage, turns = load(args.data)
    years = [str(y) for y in range(FIRST_BASE_YEAR, args.year + 1)]
    for word in args.woord or REPORT_WORDS:
        if word not in usage:
            print(f"{word}: niet in de telling (te weinig beurten over alle jaren)")
            continue
        counts = {y: int(usage[word][y]) for y in years}
        before = sum(counts.values()) - counts[str(args.year)]
        print(f"{word}: {counts[str(args.year)]} beurten in {args.year}, {before} in {years[0]} tot en met {years[-2]}")
        for y in years:
            print(f"  {y}  {counts[y]:4}  {counts[y] / turns[y] * 10000:5.1f} per 10.000")


if __name__ == "__main__":
    main()
