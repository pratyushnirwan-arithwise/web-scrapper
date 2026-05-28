from scraper_utils.config import LANCET_JOURNALS, MAX_ITEMS
from scraper_utils.crossref import crossref_latest, crossref_record
from scraper_utils.http import get_text
from scraper_utils.mongo import save
from scraper_utils.parsing import find_links
from scraper_utils.records import article_record


SCRAPER_NAME = "lancet"
COLLECTION_NAME = "lancet"


# LANCET LOGIC: public issue page when available; Crossref fallback on block.
def scrape(limit=MAX_ITEMS):
    saved = 0
    for name, code, issn in LANCET_JOURNALS:
        if saved >= limit:
            break
        issue_url = f"https://www.thelancet.com/journals/{code}/issue/current"
        try:
            links = find_links(get_text(issue_url), issue_url, [r"/journals/.+/article/.+/abstract"])
        except Exception as exc:
            print("Lancet issue failed:", issue_url, exc)
            links = []

        records = []
        if links:
            for url, _ in links[: limit - saved]:
                try:
                    records.append(article_record(url, "The Lancet", name))
                except Exception as exc:
                    print("Lancet item failed:", url, exc)
        else:
            records = [crossref_record(item, "The Lancet", name) for item in crossref_latest(issn, limit - saved)]

        for record in records:
            save(SCRAPER_NAME, record)
            saved += 1
            print("Lancet saved:", record.get("title"))
            if saved >= limit:
                break
    return saved
