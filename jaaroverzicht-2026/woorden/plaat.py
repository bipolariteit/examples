# /// script
# requires-python = ">=3.11"
# dependencies = ["playwright>=1.50"]
# ///
"""
Tekent de afbeelding van 2048 x 2048 met de top 100 van verdwenen woorden, uit de uitvoer van `opkomend.py --verdwenen`.
De afbeelding wordt als HTML opgemaakt en met Chromium vastgelegd.

Gebruik (eenmalig vooraf: `uv run --with playwright playwright install chromium`):
    uv run plaat.py --data verdwenen-2026.csv --year 2026
"""

import argparse
import csv
import html
import tempfile
from pathlib import Path

from playwright.sync_api import sync_playwright

# Met de hand gekozen uit de lijst.
SELECTION = ["minimumloon", "witwassen", "pensioenen", "biomassa", "belastingontwijking"]
FIRST_YEAR = 2018
SIZE = 1024  # in CSS-pixels; de afbeelding is twee keer zo groot
HERE = Path(__file__).resolve().parent

# De lettertypen van bipolariteit.org (Open Font License, zie fonts/).
FONT_CSS = "".join(
    f'@font-face {{ font-family: {family}; src: url("{(HERE / "fonts" / name).as_uri()}"); font-weight: {weight}; {extra}}}\n'
    for family, name, weight, extra in [
        ("Archivo", "archivo-var.woff2", "100 900", "font-stretch: 62% 125%; "),
        ("Literata", "literata-var.woff2", "200 900", ""),
    ]
)
CSS = """
* { margin: 0; padding: 0; box-sizing: border-box; }
body { width: 1024px; height: 1024px; padding: 28px 32px 20px; background: #eceef0; color: #1a2031; font-family: Archivo, sans-serif;
  display: flex; flex-direction: column; }
header { display: flex; align-items: center; gap: 12px; font-size: 20px; font-weight: 800; font-stretch: 115%; }
header img { width: 46px; }
header small { margin-left: auto; font-size: 16px; font-weight: 600; font-stretch: 85%; color: #4b5366; }
h1 { font-size: 36px; font-weight: 800; font-stretch: 108%; margin-top: 10px; white-space: nowrap; }
p { font-family: Literata, serif; font-size: 16px; color: #4b5366; margin-top: 2px; }
section { background: #fbfbfc; border-radius: 10px; }
h2 { font-size: 15px; font-weight: 700; font-stretch: 85%; color: #4b5366; }
.boven { padding: 12px 20px; margin-top: 14px; }
.vijf { display: flex; justify-content: space-between; margin-top: 6px; }
.vijf strong { display: block; font-size: 19px; font-weight: 800; font-stretch: 90%; color: #434baa; }
.vijf svg { display: block; margin: 4px 0 2px; }
.vijf em { font-style: normal; font-size: 15px; color: #4b5366; }
.lijst { flex: 1; margin-top: 12px; padding: 12px 20px 8px; display: flex; flex-direction: column; min-height: 0; }
.kop { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); column-gap: 14px; margin-top: -14px; }
.kop div { display: flex; justify-content: flex-end; gap: 4px; }
.kop b, .kop u { width: 30px; display: flex; justify-content: flex-end; }
.kop u { width: 22px; }
ol { min-width: 0; list-style: none; flex: 1; display: grid; grid-auto-flow: column; grid-template-rows: repeat(25, 1fr);
  grid-template-columns: repeat(4, minmax(0, 1fr)); column-gap: 14px; margin-top: 4px; min-height: 0; }
li { display: flex; align-items: center; gap: 4px; font-size: 15px; font-stretch: 78%; white-space: nowrap; }
i { font-style: normal; color: #737b8e; width: 22px; text-align: right; font-size: 12px; }
span { flex: 1; } b { font-weight: 600; color: #4b5366; font-size: 14px; }
u { text-decoration: none; width: 22px; text-align: right; font-size: 13px; color: #737b8e; }
li.onze span, li.onze b, li.onze u { color: #434baa; font-weight: 800; }
footer { font-family: Literata, serif; font-size: 13px; color: #4b5366; margin-top: 8px; }
"""

# Kopje boven elke kolom: een tekstballonnetje (beurten) en een poppetje (sprekers).
COLUMN_HEADS = """<div class="kop">
<div>
<b>
<svg viewBox="0 0 16 16" width="14" height="14">
<path d="M2.5 2h11A1.5 1.5 0 0 1 15 3.5v6a1.5 1.5 0 0 1-1.5 1.5H7l-3.5 3v-3h-1A1.5 1.5 0 0 1 1 9.5v-6A1.5 1.5 0 0 1 2.5 2z" fill="#4b5366"/>
</svg>
</b>
<u>
<svg viewBox="0 0 16 16" width="14" height="14">
<circle cx="8" cy="4.5" r="3.2" fill="#737b8e"/>
<path d="M2 15c0-3.6 2.7-6 6-6s6 2.4 6 6z" fill="#737b8e"/>
</svg>
</u>
</div>
<div>
<b>
<svg viewBox="0 0 16 16" width="14" height="14">
<path d="M2.5 2h11A1.5 1.5 0 0 1 15 3.5v6a1.5 1.5 0 0 1-1.5 1.5H7l-3.5 3v-3h-1A1.5 1.5 0 0 1 1 9.5v-6A1.5 1.5 0 0 1 2.5 2z" fill="#4b5366"/>
</svg>
</b>
<u>
<svg viewBox="0 0 16 16" width="14" height="14">
<circle cx="8" cy="4.5" r="3.2" fill="#737b8e"/>
<path d="M2 15c0-3.6 2.7-6 6-6s6 2.4 6 6z" fill="#737b8e"/>
</svg>
</u>
</div>
<div>
<b>
<svg viewBox="0 0 16 16" width="14" height="14">
<path d="M2.5 2h11A1.5 1.5 0 0 1 15 3.5v6a1.5 1.5 0 0 1-1.5 1.5H7l-3.5 3v-3h-1A1.5 1.5 0 0 1 1 9.5v-6A1.5 1.5 0 0 1 2.5 2z" fill="#4b5366"/>
</svg>
</b>
<u>
<svg viewBox="0 0 16 16" width="14" height="14">
<circle cx="8" cy="4.5" r="3.2" fill="#737b8e"/>
<path d="M2 15c0-3.6 2.7-6 6-6s6 2.4 6 6z" fill="#737b8e"/>
</svg>
</u>
</div>
<div>
<b>
<svg viewBox="0 0 16 16" width="14" height="14">
<path d="M2.5 2h11A1.5 1.5 0 0 1 15 3.5v6a1.5 1.5 0 0 1-1.5 1.5H7l-3.5 3v-3h-1A1.5 1.5 0 0 1 1 9.5v-6A1.5 1.5 0 0 1 2.5 2z" fill="#4b5366"/>
</svg>
</b>
<u>
<svg viewBox="0 0 16 16" width="14" height="14">
<circle cx="8" cy="4.5" r="3.2" fill="#737b8e"/>
<path d="M2 15c0-3.6 2.7-6 6-6s6 2.4 6 6z" fill="#737b8e"/>
</svg>
</u>
</div>
</div>"""


def plural(count, one, many):
    return f"{count} {one if str(count) == '1' else many}"


def sparkline(row, years):
    values = [float(row[f"per10000_{y}"]) for y in years]
    step = 132 / (len(years) - 1)
    points = [(4 + i * step, 30 - 26 * value / max(values)) for i, value in enumerate(values)]
    line = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    end_x, end_y = points[-1]
    return (
        f'<svg width="140" height="34"><polyline points="{line}" fill="none" stroke="#434baa" stroke-width="2"/>'
        f'<circle cx="{end_x:.1f}" cy="{end_y:.1f}" r="3.5" fill="#434baa"/></svg>'
    )


def page(rows, year):
    years = range(FIRST_YEAR, year + 1)
    by_word = {row["woord"]: row for row in rows}
    selected = "".join(
        f"<div><strong>{word}</strong>{sparkline(by_word[word], years)}<em>"
        f"{plural(by_word[word][f'beurten_{year}'], 'beurt', 'beurten')} · "
        f"{plural(by_word[word]['sprekers'], 'spreker', 'sprekers')}</em></div>"
        for word in SELECTION
    )
    items = "".join(
        f'<li class="{"onze" if row["woord"] in SELECTION else ""}"><i>{number}</i>'
        f"<span>{html.escape(row['woord'])}</span><b>{row[f'beurten_{year}']}</b><u>{row['sprekers']}</u></li>"
        for number, row in enumerate(rows[:100], start=1)
    )
    logo = (HERE / "beeldmerk.svg").as_uri()
    return f"""<!doctype html><meta charset="utf-8"><style>{FONT_CSS}{CSS}</style>
<header><img src="{logo}">Bipolariteit<small>bipolariteit.org</small></header>
<h1>Verdwenen woorden in de Tweede Kamer {year}</h1>
<p>Hoogstens een derde zo vaak als gemiddeld in {FIRST_YEAR}–{year - 1}. Cijfers: aantal beurten en aantal sprekers in {year}.</p>
<section class="boven"><h2>Selectie van 5 verdwenen woorden ({FIRST_YEAR}–{year})</h2><div class="vijf">{selected}</div></section>
<section class="lijst"><h2>De top 100</h2>{COLUMN_HEADS}<ol>{items}</ol></section>
<footer>Bron: verslagen van de Tweede Kamer uit heel {year}: plenaire debatten, commissiedebatten, wetgevings- en
notaoverleggen, het vragenuur en de regeling van werkzaamheden. Namen zijn weggelaten. Geteld zijn beurten: een woord
telt één keer per beurt.</footer>
"""


def screenshot(content, target):
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        source = Path(folder) / "plaat.html"
        source.write_text(content, encoding="utf-8")
        browser = playwright.chromium.launch(args=["--allow-file-access-from-files"])
        tab = browser.new_page(viewport={"width": SIZE, "height": SIZE}, device_scale_factor=2)
        tab.goto(source.as_uri())
        tab.evaluate("() => document.fonts.ready")
        tab.screenshot(path=target)
        browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--data", type=Path, default=Path("verdwenen-2026.csv"), help="uitvoer van opkomend.py --verdwenen"
    )
    parser.add_argument("--year", type=int, default=2026, help="kalenderjaar (%(default)s)")
    parser.add_argument("--out", type=Path, default=Path("top100-verdwenen.png"), help="afbeelding (%(default)s)")
    args = parser.parse_args()
    with args.data.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    screenshot(page(rows, args.year), args.out)


if __name__ == "__main__":
    main()
