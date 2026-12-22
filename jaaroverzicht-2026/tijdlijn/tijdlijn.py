"""
Narekenen van "De tijdlijn van het jaar" van het jaaroverzicht van bipolariteit.org: de uren debat per week.

Leest alleen openbare data (debatten.csv.gz uit bipolariteit-data, map `jaaroverzicht/`): per debat het begin en
het einde.

Gebruik:
    python tijdlijn.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    python tijdlijn.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
"""

import argparse
import csv
import gzip
import io
import json
import urllib.request
from datetime import date, datetime
from pathlib import Path


def read(source, name):
    """De inhoud van een gzip-bestand in een map of onder een URL, als tekst."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            raw = response.read()
    else:
        raw = (Path(source) / name).read_bytes()
    # Een server kan het bestand al uitgepakt afleveren.
    return (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8")


def weeks(rows, year):
    """Per ISO-week van `year` de uren, het aantal debatten en het aantal dat na middernacht eindigde. Een debat
    telt in de week waarin het begon."""
    result = {}
    for number in range(1, date(year, 12, 28).isocalendar().week + 1):
        result[f"{year}-W{number:02d}"] = {"uren": 0.0, "debatten": 0, "nachtelijk": 0}
    for row in rows:
        if not row["begin"].startswith(str(year)):
            continue
        start, end = datetime.fromisoformat(row["begin"]), datetime.fromisoformat(row["einde"])
        iso = start.date().isocalendar()
        week = result.get(f"{iso.year}-W{iso.week:02d}")
        if week is None:  # de eerste dagen van januari kunnen in de laatste week van het jaar ervoor vallen
            continue
        week["uren"] += (end - start).total_seconds() / 3600
        week["debatten"] += 1
        week["nachtelijk"] += end.date() > start.date()
    return [{"week": label, **values, "uren": round(values["uren"], 1)} for label, values in result.items()]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True, help="map of URL met debatten.csv.gz")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=Path("tijdlijn.json"))
    args = parser.parse_args()
    rows = list(csv.DictReader(io.StringIO(read(args.data, "debatten.csv.gz"))))
    result = weeks(rows, args.year)
    args.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    busiest = max(result, key=lambda w: w["uren"])
    print(f"{sum(w['debatten'] for w in result)} debatten, {sum(w['nachtelijk'] for w in result)} na middernacht")
    print(f"drukste week: {busiest['week']} met {busiest['uren']} uur")


if __name__ == "__main__":
    main()
