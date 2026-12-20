"""
Narekenen van "Waar gaan de uren debat heen" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (debatuur-verdeling.csv uit bipolariteit-data, map `jaaroverzicht/`): per debat, of per termijn bij een
plenair debat, de debatvorm, de termijn, het beleidsterrein, de uren en het aandeel spreektijd van Kamerleden, bewindslieden en voorzitter.
Het sankey telt die uren op in vier lagen: debatvorm, termijn (bij plenaire debatten; anders Geen termijnen),
beleidsterrein (de grootste acht, de rest als Overig) en wie er sprak.

Gebruik:
    python debatuur.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    python debatuur.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
"""

import argparse
import collections
import csv
import io
import json
import urllib.request
from pathlib import Path

TOP_AREAS = 8
OTHER = "Overig"
SPEAKERS = ("Kamerleden", "Bewindslieden", "Voorzitter")


def read(source, name):
    """De tekst van een bestand in een map of onder een URL."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            return response.read().decode("utf-8")
    return (Path(source) / name).read_text(encoding="utf-8")


def flows(rows, top=TOP_AREAS):
    """De stromen van het sankey in uren: debatvorm -> termijn -> beleidsterrein -> wie sprak."""
    by_area = collections.Counter()
    for row in rows:
        by_area[row["terrein"]] += float(row["uren"])
    named = [area for area, _ in by_area.most_common() if area != OTHER]
    kept = set(sorted(named, key=lambda area: -by_area[area])[:top])
    form_term = collections.Counter()
    term_area = collections.Counter()
    area_speaker = collections.Counter()
    for row in rows:
        hours = float(row["uren"])
        area = row["terrein"] if row["terrein"] in kept else OTHER
        form_term[(row["vorm"], row["termijn"])] += hours
        term_area[(row["termijn"], area)] += hours
        shares = [row["aandeel_kamerleden"], row["aandeel_bewindslieden"], row["aandeel_voorzitter"]]
        if shares[0] == "":
            area_speaker[(area, "Niet gemeten")] += hours
            continue
        for name, share in zip(SPEAKERS, shares, strict=True):
            area_speaker[(area, name)] += hours * float(share)
    links = []
    for counter in (form_term, term_area, area_speaker):
        for (source, target), hours in sorted(counter.items(), key=lambda item: (-item[1], item[0])):
            if hours >= 0.05:
                links.append({"van": source, "naar": target, "uren": round(hours, 1)})
    return links


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True, help="map of URL met debatuur-verdeling.csv")
    parser.add_argument("--out", type=Path, default=Path("debatuur.json"))
    args = parser.parse_args()
    rows = list(csv.DictReader(io.StringIO(read(args.data, "debatuur-verdeling.csv"))))
    links = flows(rows)
    args.out.write_text(json.dumps(links, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(float(row["uren"]) for row in rows)
    print(f"{len(rows)} rijen (debatten en termijnen), {total:,.0f} uur")
    by_speaker = collections.Counter()
    for link in links:
        if link["naar"] in (*SPEAKERS, "Niet gemeten"):
            by_speaker[link["naar"]] += link["uren"]
    for name, hours in by_speaker.most_common():
        print(f"{name}: {hours:,.0f} uur ({100 * hours / total:.0f}%)")


if __name__ == "__main__":
    main()
