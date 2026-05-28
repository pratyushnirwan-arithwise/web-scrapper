from scraper_utils.config import MAX_ITEMS, SPRINGER_API_KEY, SPRINGER_JOURNALS
from scraper_utils.crossref import crossref_latest, crossref_record
from scraper_utils.http import get_json
from scraper_utils.mongo import save
from scraper_utils.parsing import html_to_text, make_id, now


SCRAPER_NAME = "springer"
COLLECTION_NAME = "springer_nature_api"

def scrape_crossref(limit):
    saved = 0
    for journal_name, issn in SPRINGER_JOURNALS:
        if saved >= limit:
            break
        try:
            items = crossref_latest(issn, limit - saved)
        except Exception as exc:
            print("Springer Crossref failed:", journal_name, exc)
            continue
        for item in items:
            if saved >= limit:
                break
            record = crossref_record(item, "Springer Nature", journal_name)
            record["scrape_note"] = "Springer Nature research paper metadata from Crossref."
            save(SCRAPER_NAME, record)
            saved += 1
            print("Springer saved:", record.get("title"))
    return saved


# SPRINGER NATURE LOGIC: official API when key exists; Crossref fallback otherwise.
def scrape(limit=MAX_ITEMS, query="cancer oncology"):
    if not SPRINGER_API_KEY:
        return scrape_crossref(limit)
    data = get_json(
        "https://api.springernature.com/metadata/v1/articles",
        {"q": query, "p": limit, "api_key": SPRINGER_API_KEY},
    )
    saved = 0
    for item in data.get("records", []):
        urls = item.get("url") or []
        record = {
            "_id": make_id("Springer Nature API", doi=item.get("doi"), title=item.get("title")),
            "source": "Springer Nature API",
            "source_section": query,
            "url": urls[0].get("value") if urls else None,
            "title": item.get("title"),
            "subtitle": item.get("subtitle"),
            "authors": item.get("creators", []),
            "abstract": html_to_text(item.get("abstract")),
            "journal_or_event": item.get("publicationName"),
            "publisher": item.get("publisher"),
            "article_type": item.get("contentType"),
            "publication_date": item.get("publicationDate"),
            "published_online": item.get("onlineDate"),
            "published_print": item.get("printDate"),
            "doi": item.get("doi"),
            "issn": item.get("issn"),
            "isbn": item.get("isbn"),
            "volume": item.get("volume"),
            "issue": item.get("number"),
            "pages": item.get("startingPage"),
            "starting_page": item.get("startingPage"),
            "ending_page": item.get("endingPage"),
            "copyright": item.get("copyright"),
            "genre": item.get("genre"),
            "subjects": item.get("subjects", []),
            "keywords": item.get("keyword", []),
            "links": urls,
            "open_access": item.get("openaccess") == "true",
            "raw_springer": item,
            "scraped_at": now(),
        }
        save(SCRAPER_NAME, record)
        saved += 1
        print("Springer saved:", record.get("title"))
    return saved
