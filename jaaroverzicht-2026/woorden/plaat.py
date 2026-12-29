# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib", "pandas>=2", "seaborn"]
# ///
"""
Tekent de afbeelding van 1024 x 1024 met de top 100 van opkomende woorden, uit de uitvoer van `opkomend.py`.

Gebruik:
    uv run plaat.py --data opkomend-2026.csv --year 2026
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Wedge

# Met de hand gekozen uit de lijst.
SELECTION = ["modellenwerkelijkheid", "vraagcreatie", "hyperfocus", "netbewust", "middenmachten"]
FIRST_YEAR = 2018
SIZE = 1024
ROWS = 25
BLUE, INK, GREY = sns.color_palette("deep")[0], "#222222", "#777777"


def points(pixels):
    """Lettergrootte in pixels bij 100 dpi."""
    return pixels * 0.72


def balloon(axes, x, y):
    """Tekstballonnetje: aantal beurten."""
    axes.add_patch(FancyBboxPatch((x - 12, y - 6), 12, 8, boxstyle="round,pad=1", color=GREY, lw=0))
    axes.add_patch(Polygon([(x - 10, y + 2), (x - 5, y + 2), (x - 10, y + 7)], color=GREY, lw=0))


def person(axes, x, y):
    """Poppetje: aantal sprekers."""
    axes.add_patch(Circle((x - 6, y - 4), 3.2, color=GREY, lw=0))
    axes.add_patch(Wedge((x - 6, y + 7), 6.5, 180, 360, color=GREY, lw=0))


def draw(words, year, target):
    sns.set_theme()  # de standaardstijl van seaborn
    figure = plt.figure(figsize=(SIZE / 100, SIZE / 100), dpi=100, facecolor="white")
    page = figure.add_axes((0, 0, 1, 1))
    page.set_xlim(0, SIZE)
    page.set_ylim(SIZE, 0)  # y loopt naar beneden, zoals in beeldpunten
    page.axis("off")

    def text(x, y, value, size, colour=INK, **options):
        page.text(x, y, value, fontsize=points(size), color=colour, va="center", **options)

    text(30, 30, f"Opkomende woorden in de Tweede Kamer, {year}", 24)
    text(30, 58, f"Minstens drie keer zo vaak als gemiddeld in {FIRST_YEAR}–{year - 1}", 14, GREY)

    text(30, 92, f"Selectie van 5 trending woorden (per 10.000 beurten, {FIRST_YEAR}–{year})", 15)
    years = list(range(FIRST_YEAR, year + 1))
    for column, word in enumerate(SELECTION):
        row = words.loc[word]
        x = 30 + column * 196
        text(x, 118, word, 14)
        line = figure.add_axes((x / SIZE, 1 - 214 / SIZE, 150 / SIZE, 80 / SIZE))
        values = row[[f"per10000_{y}" for y in years]].astype(float).to_numpy()
        sns.lineplot(x=years, y=values, ax=line, color=BLUE)
        line.plot(years[-1], values[-1], "o", color=BLUE, markersize=5, clip_on=False)
        line.set_ylim(0, values.max() * 1.1)
        line.axis("off")  # sparkline: alleen het verloop
        text(x, 240, f"{row[f'beurten_{year}']} beurten, {row['sprekers']} sprekers", 12, GREY)

    text(30, 276, "Top 100", 15)
    width = (SIZE - 60) / 4
    for column in range(4):
        right = 30 + (column + 1) * width - 16
        balloon(page, right - 30, 286)
        person(page, right, 286)
    for index, (word, row) in enumerate(words.head(4 * ROWS).iterrows()):
        column, line_number = divmod(index, ROWS)
        left = 30 + column * width
        right = left + width - 16
        y = 306 + line_number * 26.4
        colour = BLUE if word in SELECTION else INK
        text(left + 20, y, index + 1, 10, GREY, ha="right")
        text(left + 24, y, word, 11.5 if len(word) > 20 else 13, colour)
        text(right - 30, y, row[f"beurten_{year}"], 12, colour, ha="right")
        text(right, y, row["sprekers"], 12, GREY, ha="right")

    text(
        30,
        980,
        f"Bron: verslagen van de Tweede Kamer tot en met 17 december {year}: plenaire debatten, "
        "commissiedebatten, wetgevings- en notaoverleggen,",
        11.5,
        GREY,
    )
    text(
        30,
        998,
        "het vragenuur en de regeling van werkzaamheden. Namen zijn weggelaten. Een woord telt één keer per beurt.",
        11.5,
        GREY,
    )
    figure.savefig(target, dpi=100)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--data", type=Path, default=Path("opkomend-2026.csv"), help="uitvoer van opkomend.py")
    parser.add_argument("--year", type=int, default=2026, help="kalenderjaar (%(default)s)")
    parser.add_argument("--out", type=Path, default=Path("top100.png"), help="afbeelding (%(default)s)")
    args = parser.parse_args()
    # Zonder keep_default_na=False zou een woord als 'nan' of 'null' als ontbrekend worden gelezen.
    draw(pd.read_csv(args.data, index_col="woord", keep_default_na=False), args.year, args.out)


if __name__ == "__main__":
    main()
