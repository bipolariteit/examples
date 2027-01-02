# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "Op welke uren wordt er gedebatteerd" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (debatten-tijden.csv uit bipolariteit-data, map `jaaroverzicht/`): per debat de
soort, het begin en het einde. Een debat telt voor elk uur waarin het liep, naar het deel van dat uur dat het
duurde; een debat over middernacht telt ook bij de uren na middernacht.

Gebruik:
    uv run klok.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run klok.py
"""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

# Debatvormen die in het rapport als plenair tellen; alle andere zijn commissiedebatten.
PLENARY = {"Plenair debat", "Vragenuur", "Interpellatiedebat"}

logger = logging.getLogger(__name__)


def hour_parts(begin, end):
    """De uren waarin een debat liep, met per uur het deel (in uren) dat het duurde."""
    # De hele uren rond het debat, afgekapt op begin en einde; de verschillen zijn de delen per uur.
    edges = pd.date_range(begin.floor("h"), end.ceil("h"), freq="h").to_series(index=None).clip(begin, end)
    parts = edges.diff().shift(-1).dt.total_seconds() / 3600
    return pd.DataFrame({"uur": edges.dt.hour, "duur": parts}).iloc[:-1]


def clock(rows):
    """Uren debat per uur van de dag (0 tot en met 23), plenair en in commissies."""
    kinds = rows["soort"].isin(PLENARY).map({True: "plenair", False: "commissie"})
    begins, ends = pd.to_datetime(rows["begin"]), pd.to_datetime(rows["einde"])
    parts = pd.concat(
        [hour_parts(begin, end).assign(soort=kind) for kind, begin, end in zip(kinds, begins, ends, strict=True)]
    )
    table = parts.groupby(["soort", "uur"])["duur"].sum().unstack(fill_value=0)
    # Ook uren zonder debat staan in de uitkomst, als nul.
    table = table.reindex(index=["plenair", "commissie"], columns=range(24), fill_value=0)
    return {kind: [round(hours, 1) for hours in table.loc[kind].tolist()] for kind in table.index}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data", default=DATA_URL, help="map of URL met debatten-tijden.csv; standaard de versie op Zenodo"
    )
    parser.add_argument("--out", type=Path, default=Path("klok.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rows = pd.read_csv(f"{args.data.rstrip('/')}/debatten-tijden.csv")
    result = clock(rows)
    args.out.write_text(json.dumps(result, indent=1), encoding="utf-8")
    logger.info("%d debatten", len(rows))
    for kind, values in result.items():
        peak = values.index(max(values))
        logger.info(
            "%s: %.0f uur, het drukst tussen %d:00 en %d:00 (%.0f uur)", kind, sum(values), peak, peak + 1, values[peak]
        )


if __name__ == "__main__":
    main()
