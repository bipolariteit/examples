"""
Narekenen van "Het jaar in cijfers" en "Interrupties per jaar" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (debatten.csv.gz uit bipolariteit-data, map `jaaroverzicht/`): per debat de tijden en
het aantal beurten, interrupties en woorden.

Gebruik:
    python jaarcijfers.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    python jaarcijfers.py --data https://cdn.jsdelivr.net/gh/bipolariteit/bipolariteit-data@main/jaaroverzicht
"""

import argparse
import csv
import gzip
import io
import json
import urllib.request
from datetime import datetime
from pathlib import Path

FIRST_YEAR = 2018
# Voor het hoogste tempo telt een debat pas vanaf een uur.
MIN_PEAK_MINUTES = 60


def read(source, name):
    """De inhoud van een gzip-bestand in een map of onder een URL, als tekst."""
    if str(source).startswith("http"):
        with urllib.request.urlopen(f"{str(source).rstrip('/')}/{name}") as response:
            raw = response.read()
    else:
        raw = (Path(source) / name).read_bytes()
    # Een server kan het bestand al uitgepakt afleveren.
    return (gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw).decode("utf-8")


def hours(row):
    return (datetime.fromisoformat(row["einde"]) - datetime.fromisoformat(row["begin"])).total_seconds() / 3600


def figures(rows, year):
    """Per jaar de cijfers over alle debatten waarvan een verslag bestaat."""
    result = []
    for y in range(FIRST_YEAR, year + 1):
        debates = [r for r in rows if r["begin"].startswith(str(y)) and r["verslag"] == "1"]
        turns = sum(int(r["beurten"]) for r in debates)
        interruptions = sum(int(r["interrupties"]) for r in debates)
        words = sum(int(r["woorden"]) for r in debates)
        result.append(
            {
                "jaar": y,
                "debatten": len(debates),
                "uren": round(sum(hours(r) for r in debates)),
                "beurten": turns,
                "sprekers": len({speaker for r in debates for speaker in r["sprekers"].split()}),
                "woorden": words,
                "interrupties": interruptions,
                "aandeel_interrupties": round(interruptions / turns, 4) if turns else None,
                "woorden_per_beurt": round(words / turns) if turns else None,
            }
        )
    return result


def interruption_peak(rows, year):
    """Het debat van minstens een uur met de meeste interrupties per minuut."""
    candidates = []
    for r in rows:
        minutes = round(hours(r) * 60)
        if (
            r["begin"].startswith(str(year))
            and r["verslag"] == "1"
            and minutes >= MIN_PEAK_MINUTES
            and int(r["interrupties"])
        ):
            candidates.append((int(r["interrupties"]) / minutes, minutes, int(r["interrupties"]), r["onderwerp"]))
    if not candidates:
        return None
    per_minute, minutes, interruptions, subject = max(candidates, key=lambda c: c[0])
    return {"onderwerp": subject, "minuten": minutes, "interrupties": interruptions, "per_minuut": round(per_minute, 4)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", required=True, help="map of URL met debatten.csv.gz")
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=Path("jaarcijfers.json"))
    args = parser.parse_args()
    rows = list(csv.DictReader(io.StringIO(read(args.data, "debatten.csv.gz"))))
    result = {"cijfers": figures(rows, args.year), "interrupties_piek": interruption_peak(rows, args.year)}
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in result["cijfers"]:
        print(
            f"{f['jaar']}: {f['debatten']} debatten, {f['uren']} uur, {f['beurten']} beurten, {f['interrupties']} interrupties"
        )
    peak = result["interrupties_piek"]
    if peak:
        print(f"hoogste tempo: {peak['per_minuut']:.2f} interrupties per minuut, {peak['onderwerp']}")


if __name__ == "__main__":
    main()
