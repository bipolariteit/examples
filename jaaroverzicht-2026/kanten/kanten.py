"""
Narekenen van "Hoe bipolair was het debat" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (kanten-argumenten.json uit bipolariteit-data, map `jaaroverzicht/`): per onderwerp en
partij (met minstens `minimum_argumenten` voor of tegen, bij abortus 3) het aantal voor- en tegenargumenten. De kant van een partij volgt uit de regel in het bestand: staat
minstens twee derde van de argumenten aan één kant, dan noemt de partij bijna altijd die kant, anders beide.
Het labelen van de argumenten is gedaan door een taalmodel en is hier niet na te rekenen.

Gebruik:
    python kanten.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    python kanten.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
"""

import argparse
import json
import urllib.request
from collections import Counter
from pathlib import Path


def read(source, name):
    """De tekst van een bestand in een map of onder een URL."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            return response.read().decode("utf-8")
    return (Path(source) / name).read_text(encoding="utf-8")


def side_of(pro, contra, share):
    """ "voor" of "tegen" als minstens `share` van de argumenten aan die kant staat, anders "beide"."""
    total = pro + contra
    top, bottom = share
    if pro * bottom >= top * total:
        return "voor"
    if contra * bottom >= top * total:
        return "tegen"
    return "beide"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True, help="map of URL met kanten-argumenten.json")
    args = parser.parse_args()
    data = json.loads(read(args.data, "kanten-argumenten.json"))
    rules = data["kanten_regels"]
    pairs = []
    for topic in data["kanten"]:
        for party in topic["partijen"]:
            side = side_of(party["voor"], party["tegen"], rules["aandeel"])
            pairs.append((topic["naam"], party["partij"], side))
    count = Counter(side for _topic, _party, side in pairs)
    both = Counter(party for _topic, party, side in pairs if side == "beide")
    print(f"{len(data['kanten'])} onderwerpen, {len(pairs)} combinaties van partij en onderwerp")
    print(f"bijna altijd voor: {count['voor']}, bijna altijd tegen: {count['tegen']}, beide kanten: {count['beide']}")
    print(f"een kant: {count['voor'] + count['tegen']} van de {len(pairs)}")
    print(f"partijen met beide kanten bij meer dan één onderwerp: {sum(1 for n in both.values() if n > 1)}")
    for topic, party, side in pairs:
        if side == "beide":
            print(f"  beide kanten: {party} bij {topic}")


if __name__ == "__main__":
    main()
