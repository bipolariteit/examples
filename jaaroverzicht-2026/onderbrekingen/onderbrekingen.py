"""
Narekenen van "Wie wordt het meest onderbroken" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (microfoon-debatten.csv en microfoon-gebeurtenissen.csv.gz uit bipolariteit-data, map
`jaaroverzicht/`): de microfoontijdlijn van Debat Direct per debat, met per gebeurtenis het type, het
tijdstip en bij een bewindspersoon of Kamerlid de naam.

Een beurt duurt tot de volgende gebeurtenis (volgende spreker, interruptie of voorzitter), maximaal drie uur.
Een interruptie telt bij degene die op dat moment het woord heeft. Per naam wordt samengeteld, want dezelfde
persoon kan meer dan één persoons-id hebben. Bewindslieden met minder dan 10 uur aan het woord vallen af,
Kamerleden met minder dan 5 uur.

Gebruik:
    python onderbrekingen.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    python onderbrekingen.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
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

CAP_SECONDS = 180 * 60
MIN_HOURS = 10
MIN_HOURS_MEMBERS = 5
LONGEST_SHOWN = 10
MEMBERS_SHOWN = 10
RESET_EVENTS = ("suspended", "debate_part_start", "debate_start")


def read(source, name):
    """De bytes van een bestand in een map of onder een URL."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            return response.read()
    return (Path(source) / name).read_bytes()


def measure(events, group):
    """Spreektijd (seconden) en aantal interrupties per persoons-id uit `group`, en de beurten aan een stuk."""
    speaking = defaultdict(float)
    interrupted = Counter()
    stretches = []
    current = None
    for index, event in enumerate(events):
        kind = event["type"]
        if kind not in ("speaker", "interrupter", "chairman"):
            if kind in RESET_EVENTS:
                current = None
            continue
        following = events[index + 1] if index + 1 < len(events) else None
        seconds = (following["moment"] - event["moment"]).total_seconds() if following else 0
        seconds = max(0, min(seconds, CAP_SECONDS))
        person = event["persoon"]
        if kind == "speaker":
            current = person
        if kind == "interrupter" and current in group:
            interrupted[current] += 1
        if kind != "chairman" and person in group:
            speaking[person] += seconds
            if kind == "speaker":
                stretches.append((seconds, person, event["moment"]))
    return speaking, interrupted, stretches


def load(source):
    """({debat: rij van microfoon-debatten.csv}, {debat: gebeurtenissen op tijd}), met `moment` als datetime."""
    debates = {
        row["debat"]: row for row in csv.DictReader(io.StringIO(read(source, "microfoon-debatten.csv").decode()))
    }
    text = gzip.decompress(read(source, "microfoon-gebeurtenissen.csv.gz")).decode("utf-8")
    events = defaultdict(list)
    for row in csv.DictReader(io.StringIO(text)):
        row["moment"] = datetime.fromisoformat(row["tijd"])
        events[row["debat"]].append(row)
    for rows in events.values():
        rows.sort(key=lambda row: row["moment"])
    return debates, events


def analyse(debates, events):
    """De lijsten van het jaaroverzicht: bewindslieden, Kamerleden en de langste beurten."""
    hours = defaultdict(float)
    interrupted = Counter()
    titles = defaultdict(Counter)
    member_hours = defaultdict(float)
    member_interrupted = Counter()
    member_party = defaultdict(Counter)
    longest = {}  # naam -> (seconden, debat, begintijd)
    for key, rows in events.items():
        names = {row["persoon"]: row["naam"] for row in rows if row["naam"]}
        ministers = {row["persoon"] for row in rows if row["rol"] == "bewindspersoon"}
        members = {row["persoon"] for row in rows if row["rol"] == "kamerlid"}
        for row in rows:
            if row["rol"] == "bewindspersoon":
                titles[row["naam"]][row["functie"]] += 1
            if row["rol"] == "kamerlid" and row["partij"]:
                member_party[row["naam"]][row["partij"]] += 1
        speaking, interruptions, stretches = measure(rows, ministers)
        member_speaking, member_interruptions, _ = measure(rows, members)
        for person, seconds in member_speaking.items():
            member_hours[names[person]] += seconds / 3600
            member_interrupted[names[person]] += member_interruptions[person]
        for person, seconds in speaking.items():
            hours[names[person]] += seconds / 3600
            interrupted[names[person]] += interruptions[person]
        for seconds, person, moment in stretches:
            if names[person] not in longest or seconds > longest[names[person]][0]:
                longest[names[person]] = (seconds, key, moment)
    ministers_out = []
    dropped = []
    for name, total in hours.items():
        if total < MIN_HOURS:
            dropped.append((total, name))
            continue
        count = interrupted[name]
        ministers_out.append(
            {
                "naam": name,
                "functie": titles[name].most_common(1)[0][0],
                "uren": round(total, 1),
                "interrupties": count,
                "seconden_tussen": round(total * 3600 / count) if count else None,
            }
        )
    ministers_out.sort(key=lambda person: (person["seconden_tussen"] or 10**9, person["naam"]))
    stretches_out = []
    for name, (seconds, key, moment) in longest.items():
        if hours[name] < MIN_HOURS:
            continue
        start = debates[key]["video_start"]
        offset = max(0, int((moment - datetime.fromisoformat(start)).total_seconds())) if start else None
        stretches_out.append(
            {
                "naam": name,
                "minuten": round(seconds / 60, 1),
                "datum": debates[key]["datum"],
                "soort": debates[key]["soort"],
                "onderwerp": debates[key]["onderwerp"],
                "video": f"/debatten/videospeler/?id={key}" + (f"&t={offset}" if offset is not None else ""),
            }
        )
    stretches_out.sort(key=lambda item: -item["minuten"])
    members_out = []
    for name, total in member_hours.items():
        count = member_interrupted[name]
        if total >= MIN_HOURS_MEMBERS and count:
            party = member_party[name].most_common(1)[0][0] if member_party[name] else None
            members_out.append(
                {
                    "naam": name,
                    "partij": party,
                    "uren": round(total, 1),
                    "interrupties": count,
                    "seconden_tussen": round(total * 3600 / count),
                }
            )
    members_out.sort(key=lambda person: (person["seconden_tussen"], person["naam"]))
    dropped.sort(reverse=True)
    return {
        "bewindslieden": ministers_out,
        "langste_beurten": stretches_out[:LONGEST_SHOWN],
        "kamerleden": members_out[:MEMBERS_SHOWN],
        "uitvallers": {"aantal": len(dropped), "namen": [name for _, name in dropped]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True, help="map of URL met de microfoonbestanden")
    parser.add_argument("--out", type=Path, default=Path("onderbrekingen.json"))
    args = parser.parse_args()
    debates, events = load(args.data)
    result = analyse(debates, events)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    print(
        f"{len(debates)} debatten, {len(result['bewindslieden'])} bewindslieden, {result['uitvallers']['aantal']} uitvallers"
    )
    print("Het vaakst onderbroken bewindslieden (om de zoveel seconden):")
    for person in result["bewindslieden"][:5]:
        print(f"  {person['naam']}: {person['seconden_tussen']} s ({person['uren']} uur)")
    print("Langste beurten:")
    for item in result["langste_beurten"][:5]:
        print(f"  {item['naam']}: {item['minuten']} min, {item['soort']} {item['datum']}")
    print("Het vaakst onderbroken Kamerleden:")
    for person in result["kamerleden"][:5]:
        print(f"  {person['naam']} ({person['partij']}): {person['seconden_tussen']} s ({person['uren']} uur)")


if __name__ == "__main__":
    main()
