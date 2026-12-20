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
from datetime import datetime, timedelta
from pathlib import Path

CAP_SECONDS = 180 * 60
MIN_HOURS = 10
MIN_HOURS_MEMBERS = 5
WINDOW = timedelta(minutes=5)
LEAD_SECONDS = 15
RESET_EVENTS = ("suspended", "debate_part_start", "debate_start")


def read(source, name):
    """De bytes van een bestand in een map of onder een URL."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            return response.read()
    return (Path(source) / name).read_bytes()


def measure(events, group):
    """Spreektijd (seconden), aantal interrupties en tijdstippen daarvan per persoons-id uit `group`, en de beurten
    aan een stuk."""
    speaking = defaultdict(float)
    interrupted = Counter()
    interruptions_at = defaultdict(list)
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
            interruptions_at[current].append(event["moment"])
        if kind != "chairman" and person in group:
            speaking[person] += seconds
            if kind == "speaker":
                stretches.append((seconds, person, event["moment"]))
    return speaking, interrupted, stretches, interruptions_at


def busiest_window(moments):
    """(aantal, begintijd) van het venster van vijf minuten met de meeste interrupties."""
    best = (0, None)
    first = 0
    for index, moment in enumerate(moments):
        while moment - moments[first] > WINDOW:
            first += 1
        if index - first + 1 > best[0]:
            best = (index - first + 1, moments[first])
    return best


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


def fragment(debates, key, moment, seconds_before=0, **extra):
    """Een fragment van een debat met een link naar de videospeler van de site."""
    start = debates[key]["video_start"]
    offset = max(0, int((moment - datetime.fromisoformat(start)).total_seconds()) - seconds_before) if start else None
    return {
        "datum": debates[key]["datum"],
        "soort": debates[key]["soort"],
        "onderwerp": debates[key]["onderwerp"],
        "video": f"/debatten/videospeler/?id={key}" + (f"&t={offset}" if offset is not None else ""),
        **extra,
    }


def keep(store, name, key, seconds, moment):
    """Houdt per naam de langste beurt aan een stuk over alle debatten bij."""
    if name not in store or seconds > store[name][0]:
        store[name] = (seconds, key, moment)


def keep_busiest(store, name, key, moments):
    """Houdt per naam het drukste venster van vijf minuten over alle debatten bij."""
    count, started = busiest_window(moments) if moments else (0, None)
    if count > store.get(name, (0,))[0]:
        store[name] = (count, key, started)


def analyse(debates, events):
    """De lijsten van het jaaroverzicht: bewindslieden en Kamerleden, elk met het drukste moment van vijf
    minuten en de langste beurt aan een stuk als fragment."""
    hours = defaultdict(float)
    interrupted = Counter()
    titles = defaultdict(Counter)
    member_hours = defaultdict(float)
    member_interrupted = Counter()
    member_party = defaultdict(Counter)
    longest, busiest = {}, {}
    member_longest, member_busiest = {}, {}
    for key, rows in events.items():
        names = {row["persoon"]: row["naam"] for row in rows if row["naam"]}
        ministers = {row["persoon"] for row in rows if row["rol"] == "bewindspersoon"}
        members = {row["persoon"] for row in rows if row["rol"] == "kamerlid"}
        for row in rows:
            if row["rol"] == "bewindspersoon":
                titles[row["naam"]][row["functie"]] += 1
            if row["rol"] == "kamerlid" and row["partij"]:
                member_party[row["naam"]][row["partij"]] += 1
        for group, total, count, long_store, busy_store in (
            (ministers, hours, interrupted, longest, busiest),
            (members, member_hours, member_interrupted, member_longest, member_busiest),
        ):
            speaking, interruptions, stretches, moments = measure(rows, group)
            for person, seconds in speaking.items():
                total[names[person]] += seconds / 3600
                count[names[person]] += interruptions[person]
                keep_busiest(busy_store, names[person], key, moments.get(person, []))
            for seconds, person, moment in stretches:
                keep(long_store, names[person], key, seconds, moment)

    def quiet(store, name):
        seconds, key, moment = store[name]
        return fragment(debates, key, moment, minuten=round(seconds / 60, 1))

    def busy(store, name):
        count, key, moment = store[name]
        return fragment(debates, key, moment, LEAD_SECONDS, interrupties=count, venster_minuten=5)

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
                "druk": busy(busiest, name) if name in busiest else None,
                "rustig": quiet(longest, name),
            }
        )
    ministers_out.sort(key=lambda person: (person["seconden_tussen"] or 10**9, person["naam"]))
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
                    "druk": busy(member_busiest, name) if name in member_busiest else None,
                    "rustig": quiet(member_longest, name),
                }
            )
    members_out.sort(key=lambda person: (person["seconden_tussen"], person["naam"]))
    dropped.sort(reverse=True)
    return {
        "bewindslieden": ministers_out,
        "kamerleden": members_out,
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
    print("Het vaakst onderbroken Kamerleden:")
    for person in result["kamerleden"][:5]:
        print(f"  {person['naam']} ({person['partij']}): {person['seconden_tussen']} s ({person['uren']} uur)")
        print(f"    {person['druk']['interrupties']} interrupties in 5 minuten: {person['druk']['video']}")
    print("Het minst onderbroken Kamerleden:")
    for person in result["kamerleden"][:-6:-1]:
        print(f"  {person['naam']} ({person['partij']}): {person['seconden_tussen']} s ({person['uren']} uur)")
        print(f"    {person['rustig']['minuten']} minuten zonder interrupties: {person['rustig']['video']}")


if __name__ == "__main__":
    main()
