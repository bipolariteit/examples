# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "Waar gaan de uren debat heen" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (debatuur-verdeling.csv uit bipolariteit-data, map `jaaroverzicht/`): per debat, of per termijn bij een
plenair debat, de debatvorm, de termijn, het beleidsterrein, de uren en het aandeel spreektijd van Kamerleden, bewindslieden en voorzitter.
Het sankey telt die uren op in vier lagen: debatvorm, termijn (bij plenaire debatten; anders Geen termijnen),
wie er sprak en beleidsterrein (elk terrein een eigen knoop, Overig alleen wat de Kamer zelf zo labelt).

Gebruik:
    uv run debatuur.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run debatuur.py
"""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

SPEAKERS = ("Kamerleden", "Bewindslieden", "Voorzitter")

logger = logging.getLogger(__name__)


def flows(rows):
    """De stromen van het sankey in uren: debatvorm -> termijn -> wie sprak -> beleidsterrein."""
    columns = dict(zip(("aandeel_kamerleden", "aandeel_bewindslieden", "aandeel_voorzitter"), SPEAKERS, strict=True))
    # Zonder microfoontijden is niet bekend wie er sprak.
    measured = rows["aandeel_kamerleden"].notna()
    # Van drie kolommen met aandelen naar een regel per spreker, met zijn deel van de uren.
    spoke = rows[measured].melt(
        id_vars=["termijn", "terrein", "uren"], value_vars=list(columns), var_name="spreker", value_name="aandeel"
    )
    spoke = spoke.assign(spreker=spoke["spreker"].map(columns), uren=spoke["uren"] * spoke["aandeel"])
    spoke = pd.concat([spoke, rows[~measured].assign(spreker="Niet gemeten")])
    links = []
    # Elke laag van het sankey is dezelfde optelling over een ander paar kolommen.
    for table, source, target in (
        (rows, "vorm", "termijn"),
        (spoke, "termijn", "spreker"),
        (spoke, "spreker", "terrein"),
    ):
        summed = table.groupby([source, target])["uren"].sum().reset_index()
        summed = summed.set_axis(["van", "naar", "uren"], axis=1).sort_values(
            ["uren", "van", "naar"], ascending=[False, True, True]
        )
        links += [
            {"van": van, "naar": naar, "uren": round(uren, 1)}
            for van, naar, uren in summed[summed["uren"] >= 0.05].itertuples(index=False)
        ]
    return links


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data", default=DATA_URL, help="map of URL met debatuur-verdeling.csv; standaard de versie op Zenodo"
    )
    parser.add_argument("--out", type=Path, default=Path("debatuur.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rows = pd.read_csv(f"{args.data.rstrip('/')}/debatuur-verdeling.csv")
    links = flows(rows)
    args.out.write_text(json.dumps(links, ensure_ascii=False, indent=1), encoding="utf-8")
    total = rows["uren"].sum()
    logger.info("%d rijen (debatten en termijnen), %s uur", len(rows), f"{total:,.0f}")
    speakers = pd.DataFrame(links).query("naar in @SPEAKERS or naar == 'Niet gemeten'")
    for name, hours in speakers.groupby("naar", sort=False)["uren"].sum().sort_values(ascending=False).items():
        logger.info("%s: %s uur (%.0f%%)", name, f"{hours:,.0f}", 100 * hours / total)


if __name__ == "__main__":
    main()
