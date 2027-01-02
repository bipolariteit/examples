# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "De tijdlijn van het jaar" van het jaaroverzicht van bipolariteit.org: de uren debat per week.

Leest alleen openbare data (debatten.csv.gz uit bipolariteit-data, map `jaaroverzicht/`): per debat het begin en
het einde.

Gebruik:
    uv run tijdlijn.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run tijdlijn.py
"""

import argparse
import json
import logging
from datetime import date
from pathlib import Path

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

logger = logging.getLogger(__name__)


def weeks(rows, year):
    """Per ISO-week van `year` de uren, het aantal debatten en het aantal dat na middernacht eindigde. Een debat
    telt in de week waarin het begon."""
    rows = rows[rows["begin"].str.startswith(str(year))]
    begin, end = pd.to_datetime(rows["begin"]), pd.to_datetime(rows["einde"])
    iso = begin.dt.isocalendar()
    # Nachtelijk: het debat eindigt op een latere dag dan het begon.
    debates = pd.DataFrame(
        {
            "week": iso["year"].astype(str) + "-W" + iso["week"].astype(str).str.zfill(2),
            "uren": (end - begin).dt.total_seconds() / 3600,
            "nachtelijk": end.dt.date > begin.dt.date,
        }
    )
    # De eerste dagen van januari kunnen in de laatste week van het jaar ervoor vallen; die vallen weg.
    labels = [f"{year}-W{number:02d}" for number in range(1, date(year, 12, 28).isocalendar().week + 1)]
    table = debates.groupby("week").agg(
        uren=("uren", "sum"), debatten=("uren", "size"), nachtelijk=("nachtelijk", "sum")
    )
    table = table.reindex(labels, fill_value=0)
    return [
        {"week": week, "uren": round(float(hours), 1), "debatten": int(count), "nachtelijk": int(nights)}
        for week, hours, count, nights in table.itertuples()
    ]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data", default=DATA_URL, help="map of URL met debatten.csv.gz; standaard de versie op Zenodo"
    )
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=Path("tijdlijn.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = weeks(pd.read_csv(f"{args.data.rstrip('/')}/debatten.csv.gz"), args.year)
    args.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    busiest = max(result, key=lambda w: w["uren"])
    logger.info(
        "%d debatten, %d na middernacht", sum(w["debatten"] for w in result), sum(w["nachtelijk"] for w in result)
    )
    logger.info("drukste week: %s met %s uur", busiest["week"], busiest["uren"])


if __name__ == "__main__":
    main()
