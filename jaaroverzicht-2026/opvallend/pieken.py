# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib", "numpy", "pandas>=2", "scipy"]
# ///
"""
Narekenen van "Opvallend in <jaar>" en "Uit beeld" van het jaaroverzicht van bipolariteit.org.

Leest alleen openbare data (kaart-beurten.csv.gz en kaart-gebieden.json uit bipolariteit-data, map
`jaaroverzicht/`), nooit de privédatabase. Elke beurt heeft een plek (x, y) op de plenaire kaart en een gebied
per niveau. De plekken met de meeste beurten bovenop wat op grond van alle jaren te verwachten was, zijn de
pieken. De uitvoer is een JSON-lijst en twee kaartjes met de genummerde pieken.

Gebruik:
    uv run pieken.py --year 2026 --data ../../../data/export/gepubliceerd/jaaroverzicht --top 7
    uv run pieken.py --year 2026
"""

import argparse
import json
import logging
from collections import Counter
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
from scipy.ndimage import gaussian_filter, maximum_filter

matplotlib.use("Agg")
from matplotlib import pyplot as plt

# De vastgelegde data van het jaarrapport 2026 op Zenodo (10.5281/zenodo.25526433, deze versie verandert niet).
DATA_URL = "https://zenodo.org/records/25686392/files"

BINS, SIGMA, PEAK_SIZE = 600, 4.0, 15
logger = logging.getLogger(__name__)


def load(source):
    """(datums, xy, niveaus, namen, ouders). `niveaus` heeft per beurt het gebied per niveau (L0 tot L4 en de
    getekende gebieden), -1 als de beurt op dat niveau in geen gebied ligt."""
    base = source.rstrip("/")
    table = pd.read_csv(f"{base}/kaart-beurten.csv.gz", dtype={"datum": str}, float_precision="round_trip")
    dates = table["datum"].tolist()
    numbers = table.drop(columns="datum").to_numpy(dtype=float)
    areas = pd.read_json(f"{base}/kaart-gebieden.json", typ="series", convert_axes=False)["gebieden"]
    names = {(a["niveau"], a["id"]): a["naam"] for a in areas}
    parents = {(a["niveau"], a["id"]): tuple(a["bovengebied"]) for a in areas if a["bovengebied"]}
    return dates, numbers[:, :2], numbers[:, 2:].astype(int), names, parents


def deepest_area(row, names):
    """Het diepste benoemde gebied van een beurt, als (niveau, nummer)."""
    for level in range(len(row) - 1, -1, -1):
        if (level, int(row[level])) in names:
            return level, int(row[level])
    return None


def find_peaks(xy, in_year, levels, names, parents, n, falling=False):
    """De `n` grootste lokale maxima van (beurten in het jaar - verwacht), elk genoemd naar het diepste gebied dat
    minstens de helft draagt van de grootste afwijking rond de piek. Met `falling` andersom: de plekken met de
    meeste beurten minder dan verwacht."""
    low, high = xy.min(axis=0), xy.max(axis=0)
    cell = (high - low) / (BINS - 1)

    def density(points):
        hist = np.histogram2d(points[:, 0], points[:, 1], bins=BINS, range=list(zip(low, high, strict=True)))[0]
        return gaussian_filter(hist, SIGMA)

    # Verwacht: het aandeel van het jaar in alle beurten, toegepast op de dichtheid op elke plek.
    base = in_year.mean()
    sign = -1 if falling else 1
    excess = sign * (density(xy[in_year]) - base * density(xy))
    # Een piek is een cel die de hoogste is in zijn omgeving en boven nul ligt.
    maxima = np.argwhere((excess == maximum_filter(excess, size=PEAK_SIZE)) & (excess > 0))
    found, seen = [], set()
    for ix, iy in sorted(maxima.tolist(), key=lambda m: -excess[m[0], m[1]]):
        # De beurten rond de piek, en welk deel daarvan uit het jaar komt.
        centre = low + cell * [ix, iy]
        near = (((xy - centre) / cell) ** 2).sum(axis=1) < (2 * SIGMA) ** 2
        year = near & in_year
        keys = [deepest_area(row, names) for row in levels[near]]
        total = Counter(filter(None, keys))
        in_here = Counter(k for k, y in zip(keys, year[near], strict=True) if k and y)
        if not total:
            continue
        deviation = {k: sign * (in_here[k] - base * total[k]) for k in total}
        carriers = [k for k, value in deviation.items() if value > 0 and value >= 0.5 * max(deviation.values())]
        if not carriers:
            continue
        # Van de gebieden die de afwijking dragen het diepste niveau, en daarbinnen de grootste afwijking.
        key = max(carriers, key=lambda k: (k[0], deviation[k]))
        if key in seen:
            continue
        # Het gebied als geheel moet dezelfde kant op afwijken als de piek.
        member = levels[:, key[0]] == key[1]
        if sign * ((member & in_year).sum() - base * member.sum()) <= 0:
            continue
        seen.add(key)
        chain, parent = [], parents.get(key)
        while parent in names:
            chain.insert(0, names[parent])
            parent = parents.get(parent)
        found.append(
            {
                "naam": names[key],
                "valt_onder": [name for name in chain if name != names[key]],
                "extra_beurten": int(sign * (year.sum() - base * near.sum())),
                "keer_verwacht": round(float(year.sum() / near.sum() / base), 1),
                "plek": [round(float(v), 3) for v in centre],
            }
        )
        if len(found) == n:
            break
    return sorted(found, key=lambda peak: -peak["extra_beurten"])


def draw(path, xy, in_year, peaks, title):
    """Kaartje: alle beurten grijs, die van het jaar erboven, de pieken genummerd."""
    figure, axes = plt.subplots(figsize=(9, 9), dpi=130)
    axes.scatter(xy[:, 0], xy[:, 1], s=0.3, c="#d5d8de", linewidths=0)
    axes.scatter(xy[in_year, 0], xy[in_year, 1], s=0.6, c="#3c8a2e", linewidths=0, alpha=0.6)
    for number, peak in enumerate(peaks, start=1):
        axes.annotate(
            f"{number} {peak['naam']}",
            peak["plek"],
            fontsize=9,
            ha="center",
            bbox={"boxstyle": "round,pad=0.25", "fc": "#f7f3ea", "ec": "#bfb8a6", "lw": 0.5},
        )
    axes.set_title(title)
    axes.set_aspect("equal")
    axes.axis("off")
    figure.savefig(path, bbox_inches="tight")
    plt.close(figure)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, required=True, help="kalenderjaar")
    parser.add_argument(
        "--data",
        default=DATA_URL,
        help="map of URL met kaart-beurten.csv.gz en kaart-gebieden.json; standaard de versie op Zenodo",
    )
    parser.add_argument("--top", type=int, default=7, help="aantal pieken (default 7)")
    parser.add_argument("--out", type=Path, default=Path("."), help="map voor de uitvoer (default: hier)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    dates, xy, levels, names, parents = load(args.data)
    in_year = np.array([d.startswith(str(args.year)) for d in dates])
    result = {
        "jaar": args.year,
        "beurten": len(xy),
        "beurten_in_jaar": int(in_year.sum()),
        "opvallend": find_peaks(xy, in_year, levels, names, parents, args.top),
        "verdwenen": find_peaks(xy, in_year, levels, names, parents, args.top, falling=True),
    }
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "pieken.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    draw(args.out / "kaart-opvallend.png", xy, in_year, result["opvallend"], f"Opvallend in {args.year}")
    draw(args.out / "kaart-uit-beeld.png", xy, in_year, result["verdwenen"], f"Uit beeld in {args.year}")
    for kind in ("opvallend", "verdwenen"):
        logger.info(kind)
        for number, peak in enumerate(result[kind], start=1):
            extra = -peak["extra_beurten"] if kind == "verdwenen" else peak["extra_beurten"]
            logger.info("  %d. %-32s %+d", number, peak["naam"], extra)


if __name__ == "__main__":
    main()
