from scraper_utils.config import ESMO_JOURNALS, MAX_ITEMS
from scraper_utils.crossref import crossref_latest, crossref_record
from scraper_utils.mongo import save


SCRAPER_NAME = "esmo"
COLLECTION_NAME = "esmo"

# ESMO LOGIC: papers only. Uses Crossref for ESMO-related journals,
# so navigation pages, meeting pages, news sections, and category pages are skipped.
def scrape(limit=MAX_ITEMS):
    saved = 0
    for journal_name, issn in ESMO_JOURNALS:
        if saved >= limit:
            break
        try:
            items = crossref_latest(issn, limit - saved)
        except Exception as exc:
            print("ESMO Crossref failed:", journal_name, exc)
            continue

        for item in items:
            if saved >= limit:
                break
            record = crossref_record(item, "ESMO", journal_name)
            record["scrape_note"] = "ESMO paper metadata from Crossref."
            save(SCRAPER_NAME, record)
            saved += 1
            print("ESMO saved:", record.get("title"))

    return saved
