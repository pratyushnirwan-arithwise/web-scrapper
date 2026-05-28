from scraper_utils.config import MAX_ITEMS, NATURE_JOURNALS, NATURE_SEARCH_URLS
from scraper_utils.crossref import crossref_latest, crossref_record
from scraper_utils.http import get_text
from scraper_utils.mongo import save
from scraper_utils.parsing import find_links
from scraper_utils.records import article_record


SCRAPER_NAME = "nature"
COLLECTION_NAME = "nature"


# NATURE LOGIC: search page first; Crossref fills remaining quota.
def scrape(limit=MAX_ITEMS):
    saved = 0
    for search_url in NATURE_SEARCH_URLS:
        if saved >= limit:
            break
        try:
            links = find_links(get_text(search_url), search_url, [r"/articles/"])
        except Exception as exc:
            print("Nature search failed:", search_url, exc)
            continue
        for url, _ in links:
            if saved >= limit:
                break
            try:
                record = article_record(url, "Nature", "Nature search")
                save(SCRAPER_NAME, record)
                saved += 1
                print("Nature saved:", record.get("title"))
            except Exception as exc:
                print("Nature item failed:", url, exc)

    for name, issn in NATURE_JOURNALS:
        if saved >= limit:
            break
        try:
            items = crossref_latest(issn, limit - saved)
        except Exception as exc:
            print("Nature Crossref failed:", name, exc)
            continue
        for item in items:
            record = crossref_record(item, "Nature", name)
            save(SCRAPER_NAME, record)
            saved += 1
            print("Nature saved:", record.get("title"))
            if saved >= limit:
                break
    return saved
