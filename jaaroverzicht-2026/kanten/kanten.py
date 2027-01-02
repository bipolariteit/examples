# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pandas>=2"]
# ///
"""
Narekenen van "Hoe bipolair was het debat" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (kanten-argumenten.json uit bipolariteit-data, map `jaaroverzicht/`): per onderwerp en
partij (met minstens `minimum_argumenten`, bij abortus 3) het aantal argumenten voor, tegen en zonder duidelijk
standpunt. De kant van een partij volgt uit de regel in het bestand: staat
minstens twee derde van de argumenten aan één kant (ook die zonder duidelijk standpunt tellen mee), dan noemt de partij bijna altijd die kant, anders beide.
Het labelen van de argumenten is gedaan door een taalmodel en is hier niet na te rekenen.

Gebruik:
    uv run kanten.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run kanten.py
"""

import argparse
import logging

import numpy as np
import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

logger = logging.getLogger(__name__)


def sides(data):
    """Per combinatie van onderwerp en partij de kant: "voor", "tegen" of "beide"."""
    top, bottom = data["kanten_regels"]["aandeel"]
    # Een regel per partij per onderwerp.
    pairs = pd.json_normalize(data["kanten"], "partijen", ["naam"], meta_prefix="onderwerp_")
    # Vergelijk in hele getallen (voor * 3 >= 2 * totaal), zodat precies twee derde niet door afronding wegvalt.
    enough = (pairs[["voor", "tegen"]] * bottom).ge(
        top * (pairs["voor"] + pairs["tegen"] + pairs["onduidelijk"]), axis=0
    )
    pairs["kant"] = np.select([enough["voor"], enough["tegen"]], ["voor", "tegen"], "beide")
    return pairs


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data", default=DATA_URL, help="map of URL met kanten-argumenten.json; standaard de versie op Zenodo"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    data = pd.read_json(f"{args.data.rstrip('/')}/kanten-argumenten.json", typ="series", convert_axes=False)
    pairs = sides(data)
    count = pairs["kant"].value_counts().reindex(["voor", "tegen", "beide"], fill_value=0)
    both = pairs[pairs["kant"] == "beide"]
    logger.info("%d onderwerpen, %d combinaties van partij en onderwerp", len(data["kanten"]), len(pairs))
    logger.info("bijna altijd voor: %d, bijna altijd tegen: %d, beide kanten: %d", *count)
    logger.info("een kant: %d van de %d", count["voor"] + count["tegen"], len(pairs))
    logger.info("partijen met beide kanten bij meer dan één onderwerp: %d", (both["partij"].value_counts() > 1).sum())
    for topic, party in both[["onderwerp_naam", "partij"]].itertuples(index=False):
        logger.info("  beide kanten: %s bij %s", party, topic)


if __name__ == "__main__":
    main()
