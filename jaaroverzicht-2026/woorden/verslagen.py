# /// script
# requires-python = ">=3.11"
# dependencies = ["scrapy>=2.13"]
# ///
"""
Haalt de verslagen van de Tweede Kamer op uit de Open Data API (gegevensmagazijn.tweedekamer.nl).

Per vergadering wordt de beste verslagversie bewaard (gecorrigeerde eindpublicatie, anders eindpublicatie, anders
tussenpublicatie) als `<verslag_id>.xml` met een `<verslag_id>.json` ernaast. Vanaf 2018 gaat het om enkele duizenden
bestanden en enkele gigabytes. Wat al in de map staat wordt niet opnieuw opgehaald.

Gebruik:
    uv run verslagen.py --out verslagen
"""

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlencode

import scrapy
from scrapy.crawler import CrawlerProcess

BASE_URL = "https://gegevensmagazijn.tweedekamer.nl/OData/v4/2.0/Verslag"
PAGE_SIZE = 250  # het maximum van de API


def rank(report):
    """Hoe af een versie is; een voorpublicatie (0) heeft geen tekst."""
    if report["Soort"] == "Eindpublicatie":
        return 3 if report["Status"] == "Gecorrigeerd" else 2
    return 1 if report["Soort"] == "Tussenpublicatie" else 0


class ReportsSpider(scrapy.Spider):
    name = "verslagen"

    def __init__(self, out, since, until, **kwargs):
        super().__init__(**kwargs)
        self.out = Path(out)
        self.since = since
        self.until = until
        self.best = {}  # per vergadering de beste versie

    def page(self, skip):
        query = {
            "$filter": (
                "Verwijderd eq false and Vergadering/Kamer eq 'Tweede Kamer' "
                f"and Vergadering/Datum ge {self.since}T00:00:00Z and Vergadering/Datum le {self.until}T23:59:59Z"
            ),
            "$expand": "Vergadering",
            "$orderby": "Id",
            "$top": PAGE_SIZE,
            "$skip": skip,
        }
        return scrapy.Request(
            f"{BASE_URL}?{urlencode(query)}", self.parse, errback=self.failed, cb_kwargs={"skip": skip}
        )

    async def start(self):
        yield self.page(0)

    def parse(self, response, skip):
        reports = response.json()["value"]
        for report in reports:
            meeting = report["Vergadering_Id"]
            current = self.best.get(meeting)
            if rank(report) and (
                current is None or (rank(report), report["GewijzigdOp"]) > (rank(current), current["GewijzigdOp"])
            ):
                self.best[meeting] = report
        # De API geeft bij deze bevraging geen nextLink: zelf doorbladeren tot een pagina niet vol is.
        if len(reports) == PAGE_SIZE:
            yield self.page(skip + PAGE_SIZE)
            return
        self.logger.info("%d vergaderingen met een verslag", len(self.best))
        for report in self.best.values():
            if (self.out / f"{report['Id']}.json").exists():
                continue
            yield scrapy.Request(
                f"{BASE_URL}/{report['Id']}/resource", self.save, errback=self.failed, cb_kwargs={"report": report}
            )

    def save(self, response, report):
        (self.out / f"{report['Id']}.xml").write_bytes(response.body)
        meta = {
            "verslag_id": report["Id"],
            "verslag_soort": report["Soort"],
            "verslag_status": report["Status"],
            "gewijzigd_op": report["GewijzigdOp"],
            "vergadering_id": report["Vergadering_Id"],
            "activiteit_datum": report["Vergadering"]["Datum"],
        }
        # Als laatste geschreven: alleen met dit bestand telt het verslag als opgehaald.
        (self.out / f"{report['Id']}.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    def failed(self, failure):
        self.crawler.stats.inc_value("mislukt")
        self.logger.error("niet opgehaald: %s (%s)", failure.request.url, failure.value)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", type=Path, default=Path("verslagen"), help="map voor de verslagen (%(default)s)")
    parser.add_argument("--vanaf", default="2018-01-01", help="eerste vergaderdatum (%(default)s)")
    parser.add_argument("--tot", default="2026-12-31", help="laatste vergaderdatum (%(default)s)")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    process = CrawlerProcess(
        settings={
            "USER_AGENT": "bipolariteit-examples (+https://github.com/bipolariteit/examples)",
            "AUTOTHROTTLE_ENABLED": True,
            "CONCURRENT_REQUESTS_PER_DOMAIN": 4,
            "DOWNLOAD_TIMEOUT": 180,
            "RETRY_TIMES": 4,
            "LOG_LEVEL": "INFO",
        }
    )
    crawler = process.create_crawler(ReportsSpider)
    process.crawl(crawler, out=args.out, since=args.vanaf, until=args.tot)
    process.start()
    failed = crawler.stats.get_value("mislukt", 0) + crawler.stats.get_value("spider_exceptions/count", 0)
    if failed or crawler.stats.get_value("finish_reason") != "finished":
        sys.exit(f"niet alles is opgehaald ({failed} fouten): draai het script opnieuw")


if __name__ == "__main__":
    main()
