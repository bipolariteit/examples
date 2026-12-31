# /// script
# requires-python = ">=3.11"
# dependencies = ["matplotlib", "pandas>=2", "seaborn"]
# ///
"""
Tekent de afbeelding van 1024 x 1024 met de top 100 van opkomende woorden, uit de uitvoer van `opkomend.py`.

Gebruik:
    uv run visualisatie.py --data opkomend-2026.csv --year 2026
"""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Wedge

# Met de hand gekozen uit de lijst.
SELECTION = ["modellenwerkelijkheid", "vraagcreatie", "hyperfocus", "netbewust", "middenmachten"]
# Idem voor de verdwenen woorden.
GONE_SELECTION = ["minimumloon", "witwassen", "pensioenen", "biomassa", "belastingontwijking"]
FIRST_YEAR = 2018
# De lettertypen van bipolariteit.org (Open Font License, zie fonts/).
FONTS = Path(__file__).resolve().parent / "fonts"
TABLE, HEADING, PROSE = "Archivo-Regular", "Archivo-Bold", "Literata-Regular"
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


def draw(words, year, target, gone=False):
    selection = GONE_SELECTION if gone else SELECTION
    title = "Verdwenen woorden" if gone else "Opkomende woorden"
    rule = "Hoogstens een derde van" if gone else "Minstens drie keer zo vaak als"
    sns.set_theme()  # de standaardstijl van seaborn
    figure = plt.figure(figsize=(SIZE / 100, SIZE / 100), dpi=100, facecolor="white")
    page = figure.add_axes((0, 0, 1, 1))
    page.set_xlim(0, SIZE)
    page.set_ylim(SIZE, 0)  # y loopt naar beneden, zoals in beeldpunten
    page.axis("off")

    def text(x, y, value, size, colour=INK, font=TABLE, **options):
        face = FontProperties(fname=FONTS / f"{font}.ttf", size=points(size))
        page.text(x, y, value, fontproperties=face, color=colour, va="center", **options)

    text(30, 30, f"{title} in de Tweede Kamer, {year}", 28, font=HEADING)
    text(
        30,
        58,
        f"{rule} gemiddeld in {FIRST_YEAR}–{year - 1}. Cijfers: beurten en sprekers in {year}",
        14,
        GREY,
        font=PROSE,
    )

    text(30, 92, f"Selectie van 5 woorden ({FIRST_YEAR}–{year})", 16, font=HEADING)
    years = list(range(FIRST_YEAR, year + 1))
    for column, word in enumerate(selection):
        row = words.loc[word]
        x = 30 + column * 196
        text(x, 118, word, 14)
        line = figure.add_axes((x / SIZE, 1 - 196 / SIZE, 150 / SIZE, 56 / SIZE))
        values = row[[f"per10000_{y}" for y in years]].astype(float).to_numpy()
        sns.lineplot(x=years, y=values, ax=line, color=BLUE)
        line.plot(years[-1], values[-1], "o", color=BLUE, markersize=5, clip_on=False)
        line.set_ylim(-values.max() * 0.15, values.max() * 1.15)
        line.axis("off")  # sparkline: alleen het verloop
        text(x, 224, f"{int(row[f'beurten_{year}'])} beurten, {int(row['sprekers'])} sprekers", 12, GREY)

    text(30, 262, "Top 100", 16, font=HEADING)
    width = (SIZE - 60) / 4
    for column in range(4):
        right = 30 + (column + 1) * width - 16
        balloon(page, right - 30, 272)
        person(page, right, 272)
    for index, (word, row) in enumerate(words.head(4 * ROWS).iterrows()):
        column, line_number = divmod(index, ROWS)
        left = 30 + column * width
        right = left + width - 16
        y = 294 + line_number * 26.8
        colour = BLUE if word in selection else INK
        text(left + 20, y, index + 1, 10, GREY, ha="right")
        text(left + 24, y, word, 11.5 if len(word) > 20 else 13, colour)
        text(right - 30, y, int(row[f"beurten_{year}"]), 12, colour, ha="right")
        text(right, y, int(row["sprekers"]), 12, GREY, ha="right")

    text(
        30,
        980,
        f"Bron: verslagen van de Tweede Kamer uit heel {year}: plenaire debatten, "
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
    parser.add_argument("--verdwenen", action="store_true", help="de afbeelding van de verdwenen woorden")
    parser.add_argument("--out", type=Path, default=Path("top100.png"), help="afbeelding (%(default)s)")
    args = parser.parse_args()
    # Zonder keep_default_na=False zou een woord als 'nan' of 'null' als ontbrekend worden gelezen.
    draw(pd.read_csv(args.data, index_col="woord", keep_default_na=False), args.year, args.out, args.verdwenen)


if __name__ == "__main__":
    main()
