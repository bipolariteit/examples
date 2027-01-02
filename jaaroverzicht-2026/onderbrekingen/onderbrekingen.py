# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "Wie wordt het meest onderbroken" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (microfoon-debatten.csv en microfoon-gebeurtenissen.csv.gz uit bipolariteit-data, map
`jaaroverzicht/`): de microfoontijdlijn van Debat Direct per debat, met per gebeurtenis het type, het
tijdstip en bij een bewindspersoon of Kamerlid de naam.

Een beurt duurt tot de volgende gebeurtenis (volgende spreker, interruptie of voorzitter), maximaal drie uur.
Een interruptie telt bij degene die op dat moment het woord heeft. Spreektijd is alleen de tijd van eigen beurten, niet van eigen interrupties. Per naam wordt samengeteld, want dezelfde persoon kan meer dan één persoons-id hebben.
Bewindslieden met minder dan 10 uur aan het woord vallen af, Kamerleden met minder dan 3 uur.

Gebruik:
    uv run onderbrekingen.py --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run onderbrekingen.py
"""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

CAP_SECONDS = 180 * 60
MIN_HOURS = {"bewindspersoon": 10, "kamerlid": 3}
WINDOW = pd.Timedelta(minutes=5)
LEAD_SECONDS = 15
TURNS = ["speaker", "interrupter", "chairman"]
RESETS = ["suspended", "debate_part_start", "debate_start"]
logger = logging.getLogger(__name__)


def load(source):
    """(debatten per sleutel, gebeurtenissen per debat op tijd)."""
    base = source.rstrip("/")
    debates = pd.read_csv(f"{base}/microfoon-debatten.csv", dtype=str, keep_default_na=False).set_index("debat")
    events = pd.read_csv(f"{base}/microfoon-gebeurtenissen.csv.gz", dtype=str, keep_default_na=False)
    events["moment"] = pd.to_datetime(events["tijd"], format="ISO8601", utc=True)
    events["volgorde"] = pd.factorize(events["debat"])[0]
    return debates, events.sort_values(["volgorde", "moment"], kind="stable").reset_index(drop=True)


def measure(events):
    """Voegt per gebeurtenis de duur toe en, bij een interruptie, wie op dat moment het woord had."""
    per_debate = events.groupby("debat", sort=False)
    duration = (per_debate["moment"].shift(-1) - events["moment"]).dt.total_seconds()
    events["seconden"] = duration.fillna(0).clip(0, CAP_SECONDS)
    # Het woord is van de laatste spreker, tot een pauze of een nieuw debatdeel ("" = niemand).
    holder = events["persoon"].where(events["type"] == "speaker")
    holder = holder.mask(events["type"].isin(RESETS), "")
    events["aan_het_woord"] = holder.groupby(events["debat"], sort=False).ffill()
    return events


def busiest_window(interruptions):
    """Per regel: het aantal interrupties in de vijf minuten tot en met deze, en het begin van dat venster."""
    # De momenten staan op tijd: searchsorted vindt de eerste interruptie die nog binnen het venster valt.
    moments = interruptions["moment"].reset_index(drop=True)
    first = moments.searchsorted(moments - WINDOW)
    return pd.DataFrame(
        {"aantal": pd.RangeIndex(len(moments)) - first + 1, "begin": moments.iloc[first].array},
        index=interruptions.index,
    )


def most_common(rows, column):
    """Per naam de vaakst voorkomende waarde van `column`; bij gelijke stand de eerste."""
    counts = rows[rows[column] != ""].groupby(["naam", column], sort=False).size()
    return {name: value for name, value in counts.groupby(level="naam", sort=False).idxmax()}


def fragment(debates, row, seconds_before=0, **extra):
    """Een fragment van een debat met een link naar de videospeler van de site."""
    debate = debates.loc[row.debat]
    link = f"/debatten/videospeler/?id={row.debat}"
    if debate.video_start:
        offset = (row.moment - pd.Timestamp(debate.video_start)).total_seconds()
        link += f"&t={max(0, int(offset) - seconds_before)}"
    return {"datum": debate.datum, "soort": debate.soort, "onderwerp": debate.onderwerp, "video": link, **extra}


def rank(debates, events, role):
    """Per naam met deze rol: uren aan het woord, aantal interrupties, drukste moment en langste beurt."""
    # Wie in een debat deze rol had, met de naam: tellen gaat op naam, want een persoon kan meer id's hebben.
    ids = events.loc[events["rol"] == role, ["debat", "persoon"]].drop_duplicates()
    names = events[events["naam"] != ""].groupby(["debat", "persoon"])["naam"].last().reset_index()
    who = ids.merge(names, on=["debat", "persoon"])
    # Spreektijd is alleen de tijd van eigen beurten.
    turns = events[events["type"] == "speaker"].drop(columns="naam")
    turns = turns.merge(who, on=["debat", "persoon"])

    # Een interruptie telt bij degene die op dat moment het woord had.
    hit = events.loc[events["type"] == "interrupter", ["debat", "aan_het_woord", "moment", "volgorde"]]
    hit = hit.merge(who, left_on=["debat", "aan_het_woord"], right_on=["debat", "persoon"])
    windows = [busiest_window(group) for _, group in hit.groupby(["debat", "persoon"], sort=False)]
    hit = hit.join(pd.concat(windows)).sort_values(["volgorde", "moment"], kind="stable")

    hours = turns.groupby("naam")["seconden"].sum() / 3600
    count = hit.groupby("naam").size().reindex(hours.index, fill_value=0)
    longest = turns.loc[turns.groupby("naam")["seconden"].idxmax()].set_index("naam")
    busiest = hit.loc[hit.groupby("naam")["aantal"].idxmax()].set_index("naam")

    # Per persoon de cijfers met twee fragmenten: het drukste venster en de langste beurt.
    people = []
    for name, total in hours.to_dict().items():
        busy = calm = None
        if name in busiest.index:
            row = busiest.loc[name]
            moment = pd.Series({"debat": row.debat, "moment": row.begin})
            busy = fragment(debates, moment, LEAD_SECONDS, interrupties=int(row.aantal), venster_minuten=5)
        if name in longest.index:
            quiet = longest.loc[name]
            calm = fragment(debates, quiet, minuten=round(float(quiet.seconden) / 60, 1))
        people.append(
            {
                "naam": name,
                "totaal": total,
                "uren": round(total, 1),
                "interrupties": int(count[name]),
                "seconden_tussen": round(total * 3600 / count[name]) if count[name] else None,
                "druk": busy,
                "rustig": calm,
            }
        )
    people.sort(key=lambda person: (person["seconden_tussen"] or 10**9, person["naam"]))
    return people


def analyse(debates, events):
    """De lijsten van het jaaroverzicht: bewindslieden en Kamerleden."""
    events = measure(events)
    lists = {}
    for role, column, label in (("bewindspersoon", "functie", "functie"), ("kamerlid", "partij", "partij")):
        value = most_common(events[events["rol"] == role], column)
        lists[role] = [
            {"naam": person["naam"], label: value.get(person["naam"]), **person}
            for person in rank(debates, events, role)
        ]
    ministers, members = lists["bewindspersoon"], lists["kamerlid"]
    # De drempels komen na het tellen, zodat de bewindslieden die afvallen genoemd kunnen worden.
    dropped = sorted(
        ((p["totaal"], p["naam"]) for p in ministers if p["totaal"] < MIN_HOURS["bewindspersoon"]), reverse=True
    )
    ministers = [p for p in ministers if p["totaal"] >= MIN_HOURS["bewindspersoon"]]
    members = [p for p in members if p["totaal"] >= MIN_HOURS["kamerlid"] and p["interrupties"]]
    for person in ministers + members:
        del person["totaal"]
    return {
        "bewindslieden": ministers,
        "kamerleden": members,
        "uitvallers": {"aantal": len(dropped), "namen": [name for _, name in dropped]},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data", default=DATA_URL, help="map of URL met de microfoonbestanden; standaard de versie op Zenodo"
    )
    parser.add_argument("--out", type=Path, default=Path("onderbrekingen.json"))
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    debates, events = load(args.data)
    result = analyse(debates, events)
    args.out.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    logger.info(
        "%d debatten, %d bewindslieden, %d uitvallers",
        len(debates),
        len(result["bewindslieden"]),
        result["uitvallers"]["aantal"],
    )
    for key, title in (("bewindslieden", "bewindslieden"), ("kamerleden", "Kamerleden")):
        logger.info("Het vaakst onderbroken %s (om de zoveel seconden):", title)
        for person in result[key][:5]:
            logger.info("  %s: %s s (%s uur)", person["naam"], person["seconden_tussen"], person["uren"])
            logger.info("    %d interrupties in 5 minuten: %s", person["druk"]["interrupties"], person["druk"]["video"])
    logger.info("Het minst onderbroken Kamerleden:")
    for person in result["kamerleden"][:-6:-1]:
        logger.info("  %s (%s): %s s (%s uur)", *(person[k] for k in ("naam", "partij", "seconden_tussen", "uren")))
        logger.info("    %s minuten zonder interrupties: %s", person["rustig"]["minuten"], person["rustig"]["video"])


if __name__ == "__main__":
    main()
