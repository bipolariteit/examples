# /// script
# requires-python = ">=3.11"
# dependencies = ["pandas>=2"]
# ///
"""
Narekenen van "Hip in de Kamer" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (woorden-per-jaar.csv.gz en beurten-per-jaar.json uit bipolariteit-data, map
`jaaroverzicht/`), nooit de privédatabase en geen tekst. Per woord telt het aantal beurten per jaar waarin het staat,
ook per 10.000 beurten van dat jaar. Met --woord is elk ander woord na te slaan.

Gebruik:
    uv run woorden.py --year 2026 --data ../../../data/export/gepubliceerd/jaaroverzicht
    uv run woorden.py --woord datacenter
"""

import argparse
import logging

import pandas as pd

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

# De woorden van het rapport: config/top10-year.toml, sectie [hip], in de pijplijn van bipolariteit.org.
REPORT_WORDS = ["modellenwerkelijkheid", "vraagcreatie", "hyperfocus", "netbewust", "middenmachten"]
FIRST_BASE_YEAR = 2018

logger = logging.getLogger(__name__)


def load(source):
    """(beurten per woord (rij) en jaar (kolom), beurten in totaal per jaar)."""
    base = source.rstrip("/")
    # Zonder keep_default_na=False zou een woord als 'nan' of 'null' als ontbrekend worden gelezen.
    usage = pd.read_csv(f"{base}/woorden-per-jaar.csv.gz", index_col="woord", keep_default_na=False)
    turns = pd.read_json(f"{base}/beurten-per-jaar.json", typ="series", convert_axes=False)
    return usage, turns


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, default=2026, help="kalenderjaar (default 2026)")
    parser.add_argument(
        "--data",
        default=DATA_URL,
        help="map of URL met de bestanden van bipolariteit-data; standaard de versie op Zenodo",
    )
    parser.add_argument("--woord", action="append", help="ander woord om na te slaan; mag vaker")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    usage, turns = load(args.data)
    years = [str(y) for y in range(FIRST_BASE_YEAR, args.year + 1)]
    for word in args.woord or REPORT_WORDS:
        if word not in usage.index:
            logger.info("%s: niet in de telling (te weinig beurten over alle jaren)", word)
            continue
        counts = usage.loc[word, years].astype(int)
        current = counts[str(args.year)]
        logger.info(
            "%s: %d beurten in %s, %d in %s tot en met %s",
            word,
            current,
            args.year,
            counts.sum() - current,
            years[0],
            years[-2],
        )
        for y, count, rate in zip(years, counts, counts / turns[years] * 10000, strict=True):
            logger.info("  %s  %4d  %5.1f per 10.000", y, count, rate)


if __name__ == "__main__":
    main()
