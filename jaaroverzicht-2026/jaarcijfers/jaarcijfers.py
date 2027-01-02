# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "Het jaar in cijfers" en "Interrupties per jaar" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (debatten.csv.gz uit bipolariteit-data, map `jaaroverzicht/`): per debat de tijden en
het aantal beurten, interrupties en woorden.

Gebruik:
    uv run jaarcijfers.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run jaarcijfers.py
"""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

FIRST_YEAR = 2018
# Voor het hoogste tempo telt een debat pas vanaf een uur.
MIN_PEAK_MINUTES = 60

logger = logging.getLogger(__name__)


def load(source):
    """De debatten waarvan een verslag bestaat, met jaar en klokduur."""
    rows = pd.read_csv(f"{source.rstrip('/')}/debatten.csv.gz", dtype={"sprekers": str})
    # Een debat zonder verslag heeft geen beurten en telt nergens mee.
    rows = rows[rows["verslag"] == 1].fillna({"onderwerp": "", "sprekers": ""})
    rows["jaar"] = rows["begin"].str[:4].astype(int)
    begin, end = pd.to_datetime(rows["begin"]), pd.to_datetime(rows["einde"])
    rows["uren"] = (end - begin).dt.total_seconds() / 3600
    return rows


def figures(rows, year):
    """Per jaar de cijfers over alle debatten waarvan een verslag bestaat."""
    result = []
    for y in range(FIRST_YEAR, year + 1):
        debates = rows[rows["jaar"] == y]
        turns, interruptions, words = (int(debates[c].sum()) for c in ("beurten", "interrupties", "woorden"))
        result.append(
            {
                "jaar": y,
                "debatten": len(debates),
                "uren": round(sum(debates["uren"].tolist())),
                "beurten": turns,
                # Sprekers staan als nummers met spaties ertussen; iedereen telt per jaar één keer.
                "sprekers": int(debates["sprekers"].astype(str).str.split().explode().nunique()),
                "woorden": words,
                "interrupties": interruptions,
                "aandeel_interrupties": round(interruptions / turns, 4) if turns else None,
                "woorden_per_beurt": round(words / turns) if turns else None,
            }
        )
    return result


def interruption_peak(rows, year):
    """Het debat van minstens een uur met de meeste interrupties per minuut."""
    debates = rows[(rows["jaar"] == year) & (rows["interrupties"] > 0)]
    # Klokduur van begin tot eind, schorsingen inbegrepen.
    debates = debates.assign(minuten=(debates["uren"] * 60).round().astype(int))
    debates = debates[debates["minuten"] >= MIN_PEAK_MINUTES]
    if debates.empty:
        return None
    per_minute = debates["interrupties"] / debates["minuten"]
    peak = debates.loc[per_minute.idxmax()]
    return {
        "onderwerp": peak["onderwerp"],
        "minuten": int(peak["minuten"]),
        "interrupties": int(peak["interrupties"]),
        "per_minuut": round(float(per_minute.max()), 4),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data", default=DATA_URL, help="map of URL met debatten.csv.gz; standaard de versie op Zenodo"
    )
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=Path("jaarcijfers.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rows = load(args.data)
    result = {"cijfers": figures(rows, args.year), "interrupties_piek": interruption_peak(rows, args.year)}
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    for f in result["cijfers"]:
        logger.info(
            "%s: %d debatten, %d uur, %d beurten, %d interrupties",
            *(f[key] for key in ("jaar", "debatten", "uren", "beurten", "interrupties")),
        )
    peak = result["interrupties_piek"]
    if peak:
        logger.info("hoogste tempo: %.2f interrupties per minuut, %s", peak["per_minuut"], peak["onderwerp"])


if __name__ == "__main__":
    main()
