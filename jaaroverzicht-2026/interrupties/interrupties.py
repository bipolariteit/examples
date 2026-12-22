"""
Narekenen van "Wie interrumpeert wie" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (microfoon-debatten.csv en microfoon-gebeurtenissen.csv.gz uit bipolariteit-data, map
`jaaroverzicht/`): de microfoontijdlijn van Debat Direct per debat.

Een interruptie telt bij degene die op dat moment het woord heeft. Alleen interrupties tussen Kamerleden tellen mee.
Opgeteld van partij naar partij, met per partij de grootste duo's.

Gebruik:
    python interrupties.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    python interrupties.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
"""

import argparse
import csv
import gzip
import io
import json
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

RESET_EVENTS = ("suspended", "debate_part_start", "debate_start")
TOP_DUOS = 8


def read(source, name):
    """De bytes van een bestand in een map of onder een URL."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            return response.read()
    return (Path(source) / name).read_bytes()


def load(source):
    """{debat: gebeurtenissen op tijd}, met `moment` als datetime."""
    text = gzip.decompress(read(source, "microfoon-gebeurtenissen.csv.gz")).decode("utf-8")
    events = defaultdict(list)
    for row in csv.DictReader(io.StringIO(text)):
        row["moment"] = datetime.fromisoformat(row["tijd"])
        events[row["debat"]].append(row)
    for rows in events.values():
        rows.sort(key=lambda row: row["moment"])
    return events


def count_pairs(events):
    """Het aantal interrupties per (wie, wie wordt onderbroken) tussen Kamerleden, en de partij per naam."""
    pairs = Counter()
    party = {}
    for _, rows in sorted(events.items(), key=lambda item: (item[1][0]["moment"], item[0])):
        current = None
        for row in rows:
            member = row["rol"] == "kamerlid" and row["naam"]
            if member and row["partij"]:
                party[row["naam"]] = row["partij"]
            if row["type"] in RESET_EVENTS:
                current = None
            elif row["type"] == "speaker":
                current = row["naam"] if member else None
            elif row["type"] == "interrupter" and member and current and row["naam"] != current:
                pairs[(row["naam"], current)] += 1
    return pairs, party


def analyse(events):
    pairs, party = count_pairs(events)
    flows = Counter()
    duos = {"onderbreekt": defaultdict(list), "wordt_onderbroken": defaultdict(list)}
    for (source, target), count in pairs.items():
        source_party, target_party = party.get(source, ""), party.get(target, "")
        flows[(source_party, target_party)] += count
        duo = {"van": source, "naar": target, "aantal": count}
        duos["onderbreekt"][source_party].append(duo)
        duos["wordt_onderbroken"][target_party].append(duo)
    ordered = sorted(flows.items(), key=lambda item: (-item[1], item[0]))
    largest = {
        side: {
            name: sorted(found, key=lambda duo: (-duo["aantal"], duo["van"], duo["naar"]))[:TOP_DUOS]
            for name, found in sorted(per_party.items())
        }
        for side, per_party in duos.items()
    }
    result = {
        "stromen": [{"van": source, "naar": target, "aantal": count} for (source, target), count in ordered],
        "duos": largest,
    }
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True, help="map of URL met de bestanden van bipolariteit-data")
    parser.add_argument("--out", type=Path, default=Path("interrupties.json"), help="uitvoerbestand")
    args = parser.parse_args()
    result = analyse(load(args.data))
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(flow["aantal"] for flow in result["stromen"])
    print(f"{total} interrupties tussen Kamerleden")
    for flow in result["stromen"][:10]:
        print(f"{flow['aantal']:6}  {flow['van']} onderbreekt {flow['naar']}")
    print(f"geschreven: {args.out}")


if __name__ == "__main__":
    main()
