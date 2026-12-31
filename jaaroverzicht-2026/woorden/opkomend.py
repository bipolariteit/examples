# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""
Telt de opkomende woorden van een jaar opnieuw uit de verslagen van de Tweede Kamer (eerst `verslagen.py`).

Een woord is opkomend als het in het jaar, per 10.000 beurten, minstens drie keer zo vaak viel als gemiddeld in
de jaren vanaf 2018, in minstens 25 beurten, en niet vooral als naam is
geschreven. Per woord staat erbij hoeveel sprekers het gebruikten. Een woord telt per beurt één keer. De voorzitter telt niet mee.

Schrijft `opkomend-<jaar>.csv`, op volgorde van het aantal beurten in het jaar.

Gebruik:
    uv run opkomend.py --verslagen verslagen --year 2026
"""

import argparse
import csv
import json
import logging
import re
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

NS = "{http://www.tweedekamer.nl/ggm/vergaderverslag/v1.0}"
FIRST_BASE_YEAR = 2018
MIN_TURNS = 25
MIN_LETTERS = 4  # korter telt alleen mee als afkorting (AI)
MIN_RATIO = 3.0
MAX_CAPITALIZED = 0.3  # vaker met een hoofdletter midden in de zin: een naam
# Met de hand als naam ingedeeld, omdat de hoofdletterregel ze niet vangt.
# Ook de afkortingen van ministeries en ministersposten.
NAMES = {"pro", "braun", "bdo", "lvvn", "vro", "kgg", "bho", "vae", "groenlinks", "pvda", "nsc", "bvnl", "lnv"}
SPELLINGS = {"modelwerkelijkheid": "modellenwerkelijkheid"}
WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
SENTENCE_END = '.!?:;"“”‘…\n('

logger = logging.getLogger(__name__)


def text_of(element):
    lines = []
    for paragraph in element.findall(NS + "alinea"):
        parts = ["".join(item.itertext()).strip() for item in paragraph.findall(NS + "alineaitem")]
        lines.append(" ".join(p for p in parts if p))
    return "\n".join(line for line in lines if line).strip()


def is_chair(turn, parents, text):
    if text.lower().startswith("de voorzitter:"):
        return True
    while turn in parents:
        turn = parents[turn]
        if turn.tag == NS + "activiteitdeel":
            return "voorzitter" in (turn.findtext(NS + "titel") or "").lower()
    return False


def words_in_turn(text):
    """(woorden in kleine letters, woorden met een hoofdletter midden in een zin, afkortingen)."""
    words, capitalized, acronyms = set(), set(), set()
    for match in WORD.finditer(text):
        word = match.group()
        lower = word.lower()
        words.add(lower)
        before = text[: match.start()].rstrip(" ")
        if len(word) > 1 and word.isupper():
            acronyms.add(lower)
        elif word[0].isupper() and before and before[-1] not in SENTENCE_END:
            capitalized.add(lower)
    return words, capitalized, acronyms


def count_report(task):
    """De tellingen van één verslag."""
    path, date, year = task
    root = ET.parse(path).getroot()
    parents = {child: parent for parent in root.iter() for child in parent}
    turns, per_year = Counter(), defaultdict(Counter)
    speakers, capitalized, acronyms = defaultdict(set), Counter(), Counter()
    all_capitalized, all_acronyms = Counter(), Counter()
    seen = set()
    for activity in root.iter(NS + "activiteit"):
        for turn in activity.iter():
            speaker, body = turn.find(NS + "spreker"), turn.find(NS + "tekst")
            if speaker is None or body is None:
                continue
            key = turn.get("objectid") or id(turn)
            text = text_of(body)
            current = (turn.findtext(NS + "markeertijdbegin") or date)[:4]
            if key in seen or not text or is_chair(turn, parents, text) or int(current) < FIRST_BASE_YEAR:
                continue
            seen.add(key)
            turns[current] += 1
            words, upper, short = words_in_turn(text)
            words = {SPELLINGS.get(word, word) for word in words}
            per_year[current].update(words)
            all_capitalized.update(upper)
            all_acronyms.update(short)
            if current != str(year):
                continue
            capitalized.update(upper)
            acronyms.update(short)
            name = tuple((speaker.findtext(NS + field) or "").strip().lower() for field in ("voornaam", "achternaam"))
            for word in words:
                speakers[word].add(name)
    return turns, dict(per_year), dict(speakers), capitalized, acronyms, all_capitalized, all_acronyms


def best_reports(folder, year):
    """(xml-bestand, vergaderdatum, jaar): per vergadering de meest afgewerkte versie in de map."""
    best = {}
    for meta_path in sorted(folder.rglob("*.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        final = meta["verslag_soort"] == "Eindpublicatie"
        rank = 3 if final and meta["verslag_status"] == "Gecorrigeerd" else 2 if final else 1
        xml = meta_path.with_suffix(".xml")
        # Bij gelijke status wint de laatst gewijzigde; zonder datum de grootste (een verslag groeit tijdens het debat).
        order = (rank, meta.get("gewijzigd_op", ""), xml.stat().st_size)
        meeting = meta["vergadering_id"]
        if meeting not in best or order > best[meeting][0]:
            best[meeting] = (order, (xml, meta["activiteit_datum"], year))
    return [task for _, task in best.values()]


def count(tasks):
    turns, per_year = Counter(), defaultdict(Counter)
    speakers, capitalized, acronyms = defaultdict(set), Counter(), Counter()
    all_capitalized, all_acronyms = Counter(), Counter()
    with ProcessPoolExecutor() as pool:
        for number, result in enumerate(pool.map(count_report, tasks, chunksize=8), start=1):
            turns.update(result[0])
            for y, counts in result[1].items():
                per_year[y].update(counts)
            for word, names in result[2].items():
                speakers[word] |= names
            capitalized.update(result[3])
            acronyms.update(result[4])
            all_capitalized.update(result[5])
            all_acronyms.update(result[6])
            if number % 500 == 0:
                logger.info("%d van %d verslagen", number, len(tasks))
    return turns, per_year, speakers, capitalized, acronyms, all_capitalized, all_acronyms


def rising(counts, year):
    turns, per_year, speakers, capitalized, acronyms = counts[:5]
    base = [str(y) for y in range(FIRST_BASE_YEAR, year)]
    result = []
    for word, in_year in per_year[str(year)].items():
        acronym = acronyms[word] > in_year / 2
        if (
            word in NAMES
            or in_year < MIN_TURNS
            or (len(word) < MIN_LETTERS and not acronym)
            or capitalized[word] / in_year > MAX_CAPITALIZED
        ):
            continue
        usual = sum(per_year[y][word] / turns[y] for y in base) / len(base)
        ratio = in_year / turns[str(year)] / usual if usual else None
        if ratio is not None and ratio < MIN_RATIO:
            continue
        result.append(
            {
                "woord": word,
                "verhouding": round(ratio, 1) if ratio else "",
                "sprekers": len(speakers[word]),
                **{f"beurten_{y}": per_year[y][word] for y in [*base, str(year)]},
                **{f"per10000_{y}": round(per_year[y][word] / turns[y] * 10000, 3) for y in [*base, str(year)]},
            }
        )
    result.sort(key=lambda item: (-item[f"beurten_{year}"], item["woord"]))
    return result


def disappeared(counts, year):
    """Het spiegelbeeld van `rising`: gewoonlijk vaak, in `year` hoogstens een derde daarvan."""
    turns, per_year, speakers, _, _, capitalized, acronyms = counts
    base = [str(y) for y in range(FIRST_BASE_YEAR, year)]
    total = Counter()
    for y in [*base, str(year)]:
        total.update(per_year[y])
    result = []
    for word, all_years in total.items():
        usual = sum(per_year[y][word] / turns[y] for y in base) / len(base)
        expected = usual * turns[str(year)]
        acronym = acronyms[word] > all_years / 2
        if (
            word in NAMES
            or expected < MIN_TURNS
            or (len(word) < MIN_LETTERS and not acronym)
            or capitalized[word] / all_years > MAX_CAPITALIZED
        ):
            continue
        current = per_year[str(year)][word]
        if current * MIN_RATIO > expected:
            continue
        result.append(
            {
                "woord": word,
                "gebruikelijk": round(expected),
                "sprekers": len(speakers.get(word, ())),
                **{f"beurten_{y}": per_year[y][word] for y in [*base, str(year)]},
                **{f"per10000_{y}": round(per_year[y][word] / turns[y] * 10000, 3) for y in [*base, str(year)]},
            }
        )
    result.sort(key=lambda item: (item[f"beurten_{year}"] - item["gebruikelijk"], item["woord"]))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--verslagen", type=Path, default=Path("verslagen"), help="map met de verslagen (%(default)s)")
    parser.add_argument("--year", type=int, default=2026, help="kalenderjaar (%(default)s)")
    parser.add_argument("--verdwenen", action="store_true", help="verdwenen in plaats van opkomende woorden")
    parser.add_argument("--top", type=int, default=100, help="aantal woorden in de terminal (%(default)s)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    tasks = best_reports(args.verslagen, args.year)
    if not tasks:
        parser.error(f"geen verslagen in {args.verslagen}: draai eerst verslagen.py")
    counts = count(tasks)
    kind = "verdwenen" if args.verdwenen else "opkomend"
    words = (disappeared if args.verdwenen else rising)(counts, args.year)
    target = Path(f"{kind}-{args.year}.csv")
    with target.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(words[0]))
        writer.writeheader()
        writer.writerows(words)
    for position, item in enumerate(words[: args.top], start=1):
        logger.info(
            "%3d  %-28s %5d beurten %4d sprekers",
            position,
            item["woord"],
            item[f"beurten_{args.year}"],
            item["sprekers"],
        )
    logger.info("%d verslagen, %d woorden (%s) in %s", len(tasks), len(words), kind, target)


if __name__ == "__main__":
    main()
