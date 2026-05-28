import sys

from scraper_utils.config import MAX_ITEMS
from scraper_utils.registry import discover_scrapers


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def run_all(limit=MAX_ITEMS):
    totals = {}
    for name, scraper in discover_scrapers().items():
        try:
            totals[name] = scraper(limit)
        except Exception as exc:
            totals[name] = 0
            print(f"{name} scraper failed:", exc)
    print("\nDone:", totals)
    return totals


if __name__ == "__main__":
    run_all()
