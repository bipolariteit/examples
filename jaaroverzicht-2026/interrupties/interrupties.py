# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "Wie interrumpeert wie" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (microfoon-debatten.csv en microfoon-gebeurtenissen.csv.gz uit bipolariteit-data, map
`jaaroverzicht/`): de microfoontijdlijn van Debat Direct per debat.

Een interruptie telt bij degene die op dat moment het woord heeft. Alleen interrupties tussen Kamerleden tellen mee.
Opgeteld van partij naar partij, met per partij de grootste duo's.

Gebruik:
    uv run interrupties.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run interrupties.py
"""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

RESET_EVENTS = ("suspended", "debate_part_start", "debate_start")
TOP_DUOS = 8

logger = logging.getLogger(__name__)


def load(source):
    """De gebeurtenissen: debatten op volgorde van begin, binnen een debat op tijd."""
    events = pd.read_csv(f"{source.rstrip('/')}/microfoon-gebeurtenissen.csv.gz", dtype=str, keep_default_na=False)
    events["moment"] = pd.to_datetime(events["tijd"], format="ISO8601", utc=True)
    events["start"] = events.groupby("debat")["moment"].transform("min")
    return events.sort_values(["start", "debat", "moment"], kind="stable").reset_index(drop=True)


def count_pairs(events):
    """Het aantal interrupties per (wie, wie wordt onderbroken) tussen Kamerleden, en de partij per naam."""
    # Alleen Kamerleden met een naam doen mee; hun laatst genoemde partij geldt.
    member = (events["rol"] == "kamerlid") & (events["naam"] != "")
    party = events[member & (events["partij"] != "")].groupby("naam")["partij"].last().to_dict()
    # Het woord is van de laatste spreker als dat een Kamerlid is, tot een pauze of een nieuw debatdeel.
    holder = events["naam"].where(member, "").where(events["type"] == "speaker")
    holder = holder.mask(events["type"].isin(RESET_EVENTS), "").groupby(events["debat"], sort=False).ffill().fillna("")
    hit = events[(events["type"] == "interrupter") & member].assign(doel=holder)
    # Een interruptie van jezelf of zonder Kamerlid aan het woord telt niet.
    hit = hit[(hit["doel"] != "") & (hit["doel"] != hit["naam"])]
    return hit.groupby(["naam", "doel"]).size(), party


def analyse(events):
    counts, party = count_pairs(events)
    duos = counts.rename("aantal").reset_index().rename(columns={"naam": "van", "doel": "naar"})
    duos["van_partij"] = duos["van"].map(party).fillna("")
    duos["naar_partij"] = duos["naar"].map(party).fillna("")
    order, ascending = ["aantal", "van", "naar"], [False, True, True]
    # Per partij de grootste duo's, eerst als onderbreker en dan als onderbrokene.
    largest = {
        side: {
            name: group.sort_values(order, ascending=ascending)[["van", "naar", "aantal"]]
            .head(TOP_DUOS)
            .to_dict("records")
            for name, group in duos.groupby(column)
        }
        for side, column in (("onderbreekt", "van_partij"), ("wordt_onderbroken", "naar_partij"))
    }
    flows = duos.groupby(["van_partij", "naar_partij"])["aantal"].sum().reset_index()
    flows = flows.set_axis(["van", "naar", "aantal"], axis=1).sort_values(order, ascending=ascending)
    return {"stromen": flows.to_dict("records"), "duos": largest}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data",
        default=DATA_URL,
        help="map of URL met de bestanden van bipolariteit-data; standaard de versie op Zenodo",
    )
    parser.add_argument("--out", type=Path, default=Path("interrupties.json"), help="uitvoerbestand")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    result = analyse(load(args.data))
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    logger.info("%d interrupties tussen Kamerleden", sum(flow["aantal"] for flow in result["stromen"]))
    for flow in result["stromen"][:10]:
        logger.info("%6d  %s onderbreekt %s", flow["aantal"], flow["van"], flow["naar"])
    logger.info("geschreven: %s", args.out)


if __name__ == "__main__":
    main()
