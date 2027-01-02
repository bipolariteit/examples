# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "Langste debatten" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (debatten.csv.gz uit bipolariteit-data, map `jaaroverzicht/`): per debat het
onderwerp, de tijden en wie er sprak (als nummer).

Gebruik:
    uv run debatten.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run debatten.py
"""

import argparse
import json
import logging
import re
from datetime import timedelta
from pathlib import Path

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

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

logger = logging.getLogger(__name__)


def longest(rows, year, n=10):
    """De `n` langste debatten: delen van hetzelfde onderwerp en dezelfde soort tellen samen."""
    rows = rows[rows["begin"].str.startswith(str(year)) & (rows["onderwerp"] != "")]
    # Begrotingen, beschouwingen, formatiedebatten en het vragenuur tellen niet mee.
    rows = rows[~rows["onderwerp"].str.contains(DEBATE_FORMAT)].sort_values("begin", kind="stable")
    rows = rows.assign(
        onderwerp=rows["onderwerp"].str.replace(CONTINUATION, "", regex=True).str.strip(),
        start=pd.to_datetime(rows["begin"]),
        eind=pd.to_datetime(rows["einde"]),
    ).sort_values(["onderwerp", "soort"], kind="stable")
    key = ["onderwerp", "soort"]
    # Het laatste einde van de eerdere delen met hetzelfde onderwerp en dezelfde soort.
    previous_end = rows.groupby(key)["eind"].cummax().groupby([rows[k] for k in key]).shift()
    # Een nieuw debat begint als er geen eerder deel is of het gat te groot is; cumsum nummert ze.
    debates = rows.assign(
        debat=(previous_end.isna() | (rows["start"] - previous_end > MAX_GAP)).cumsum(),
        minuten=(rows["eind"] - rows["start"]).dt.total_seconds() / 60,
        dag=rows["begin"].str[:10],
    ).groupby("debat")
    result = []
    for _, parts in debates:
        result.append(
            {
                "onderwerp": parts["onderwerp"].iloc[0],
                "soort": parts["soort"].iloc[0],
                "minuten": sum(parts["minuten"].tolist()),
                "dagen": sorted(set(parts["dag"])),
                "sprekers": int(parts["sprekers"].str.split().explode().nunique()),
            }
        )
    result.sort(key=lambda d: (-d["minuten"], d["onderwerp"], d["dagen"]))
    return [{**d, "minuten": round(d["minuten"]), "dagen": len(d["dagen"])} for d in result[:n]]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data", default=DATA_URL, help="map of URL met debatten.csv.gz; standaard de versie op Zenodo"
    )
    parser.add_argument("--year", type=int, default=2026)
    parser.add_argument("--out", type=Path, default=Path("debatten.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    url = f"{args.data.rstrip('/')}/debatten.csv.gz"
    result = longest(pd.read_csv(url, dtype=str, keep_default_na=False), args.year)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    for d in result:
        logger.info(
            "%d uur %02d min, %d dagen, %d sprekers: %s",
            d["minuten"] // 60,
            d["minuten"] % 60,
            d["dagen"],
            d["sprekers"],
            d["onderwerp"],
        )


if __name__ == "__main__":
    main()
