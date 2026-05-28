from requests import HTTPError

from scraper_utils.config import AACR_JOURNALS, AACR_RSS_PAGE, MAX_ITEMS
from scraper_utils.crossref import crossref_latest, crossref_record
from scraper_utils.feeds import feed_items
from scraper_utils.http import get_text
from scraper_utils.mongo import save
from scraper_utils.parsing import find_links
from scraper_utils.records import article_record, rss_record


SCRAPER_NAME = "aacr"
COLLECTION_NAME = "aacr_journals"

# AACR LOGIC: research papers first via Crossref journal metadata.
# RSS is fallback only if Crossref cannot fill the requested limit.
def scrape(limit=MAX_ITEMS):
    saved = 0
    for journal_name, issn in AACR_JOURNALS:
        if saved >= limit:
            break
        try:
            items = crossref_latest(issn, limit - saved)
        except Exception as exc:
            print("AACR Crossref failed:", journal_name, exc)
            continue

        for item in items:
            if saved >= limit:
                break
            record = crossref_record(item, "AACR Journals", journal_name)
            record["scrape_note"] = "AACR research paper metadata from Crossref."
            save(SCRAPER_NAME, record)
            saved += 1
            print("AACR saved:", record.get("title"))

    if saved >= limit:
        return saved

    feeds = find_links(get_text(AACR_RSS_PAGE), AACR_RSS_PAGE, [r"/rss/(current|latest|issue)", r"/rssfeed", r"/feed"])
    feeds = [(u, label or "AACR RSS") for u, label in feeds if "#" not in u and u != AACR_RSS_PAGE]

    for feed_url, label in feeds:
        if saved >= limit:
            break
        try:
            items = feed_items(feed_url)
        except Exception as exc:
            print("AACR feed failed:", feed_url, exc)
            continue
        for item in items:
            if saved >= limit:
                break
            try:
                record = article_record(item["url"], "AACR Journals", label)
                record["abstract"] = record.get("abstract") or item.get("abstract")
            except Exception as exc:
                if not (isinstance(exc, HTTPError) and exc.response is not None and exc.response.status_code == 403):
                    print("AACR item failed:", item.get("url"), exc)
                    continue
                record = rss_record(item, "AACR Journals", label)
            save(SCRAPER_NAME, record)
            saved += 1
            print("AACR saved:", record.get("title"))
    return saved
