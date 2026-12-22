"""
Narekenen van "Langste debatten" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (debatten.csv.gz uit bipolariteit-data, map `jaaroverzicht/`): per debat het
onderwerp, de tijden en wie er sprak (als nummer).

Gebruik:
    python debatten.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    python debatten.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
"""

import argparse
import csv
import gzip
import io
import json
import re
import urllib.request
from datetime import datetime, timedelta
from pathlib import Path

# Debatvormen zonder eigen onderwerp: die doen niet mee.
DEBATE_FORMAT = re.compile(
    r"algemene (?:politieke|financiële) beschouwingen|regeringsverklaring|verantwoordingsdebat|"
    r"informateur|formateur|politieke situatie|begroting|^vragenuur$",
    re.IGNORECASE,
)
CONTINUATION = re.compile(
    r"\s*\((?:voortzetting|re- en dupliek|1e TK|antwoord|[12]e termijn)[^)]*\)\s*$", re.IGNORECASE
)
# Een deel dat hooguit zoveel dagen na het vorige begint, hoort bij hetzelfde debat.
MAX_GAP = timedelta(days=7)


def read(source, name):
    """De inhoud van een gzip-bestand in een map of onder een URL, als tekst."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            raw = response.read()
    else:
        raw = (Path(source) / name).read_bytes()
    # Een server kan het bestand al uitgepakt afleveren.
    return (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8")


def longest(rows, year, n=10):
    """De `n` langste debatten: delen van hetzelfde onderwerp en dezelfde soort tellen samen."""
    debates, latest = [], {}
    for row in sorted(rows, key=lambda r: r["begin"]):
        if not row["begin"].startswith(str(year)) or not row["onderwerp"] or DEBATE_FORMAT.search(row["onderwerp"]):
            continue
        start, end = datetime.fromisoformat(row["begin"]), datetime.fromisoformat(row["einde"])
        key = (CONTINUATION.sub("", row["onderwerp"]).strip(), row["soort"])
        debate = latest.get(key)
        if debate is None or start - debate["einde"] > MAX_GAP:
            debate = {
                "onderwerp": key[0],
                "soort": key[1],
                "minuten": 0.0,
                "days": set(),
                "speakers": set(),
                "einde": end,
            }
            debates.append(debate)
            latest[key] = debate
        debate["minuten"] += (end - start).total_seconds() / 60
        debate["days"].add(row["begin"][:10])
        debate["speakers"].update(row["sprekers"].split())
        debate["einde"] = max(debate["einde"], end)
    ranked = sorted(debates, key=lambda d: (-d["minuten"], d["onderwerp"], sorted(d["days"])))[:n]
    return [
        {
            "onderwerp": d["onderwerp"],
            "soort": d["soort"],
            "minuten": round(d["minuten"]),
            "dagen": len(d["days"]),
            "sprekers": len(d["speakers"]),
        }
        for d in ranked
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True, help="map of URL met debatten.csv.gz")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=Path("debatten.json"))
    args = parser.parse_args()
    rows = list(csv.DictReader(io.StringIO(read(args.data, "debatten.csv.gz"))))
    result = longest(rows, args.year)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    for d in result:
        print(
            f"{d['minuten'] // 60} uur {d['minuten'] % 60:02d} min, {d['dagen']} dagen, {d['sprekers']} sprekers: {d['onderwerp']}"
        )


if __name__ == "__main__":
    main()
