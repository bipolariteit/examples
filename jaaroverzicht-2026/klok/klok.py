"""
Narekenen van "Op welke uren wordt er gedebatteerd" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (debatten-tijden.csv uit bipolariteit-data, map `jaaroverzicht/`): per debat de
soort, het begin en het einde. Een debat telt voor elk uur waarin het liep, naar het deel van dat uur dat het
duurde; een debat over middernacht telt ook bij de uren na middernacht.

Gebruik:
    python klok.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    python klok.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
"""

import argparse
import csv
import io
import json
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

# Debatvormen die in het rapport als plenair tellen; alle andere zijn commissiedebatten.
PLENARY = {"Plenair debat", "Vragenuur", "Interpellatiedebat"}


def read(source, name):
    """De tekst van een bestand in een map of onder een URL."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            return response.read().decode("utf-8")
    return (Path(source) / name).read_text(encoding="utf-8")


def clock(rows):
    """Uren debat per uur van de dag (0 tot en met 23), plenair en in commissies."""
    hours = {"plenair": [0.0] * 24, "commissie": [0.0] * 24}
    for row in rows:
        kind = "plenair" if row["soort"] in PLENARY else "commissie"
        moment = datetime.fromisoformat(row["begin"])
        end = datetime.fromisoformat(row["einde"])
        while moment < end:
            next_hour = moment.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
            part = min(end, next_hour)
            hours[kind][moment.hour] += (part - moment).total_seconds() / 3600
            moment = part
    return {kind: [round(h, 1) for h in values] for kind, values in hours.items()}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True, help="map of URL met debatten-tijden.csv")
    parser.add_argument("--out", type=Path, default=Path("klok.json"))
    args = parser.parse_args()
    rows = list(csv.DictReader(io.StringIO(read(args.data, "debatten-tijden.csv"))))
    result = clock(rows)
    args.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"{len(rows)} debatten")
    for kind, values in result.items():
        peak = values.index(max(values))
        print(f"{kind}: {sum(values):.0f} uur, het drukst tussen {peak}:00 en {peak + 1}:00 ({values[peak]:.0f} uur)")


if __name__ == "__main__":
    main()
