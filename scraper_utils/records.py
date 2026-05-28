import re

from .http import get_text
from .parsing import clean, first_meta, full_abstract, json_ld, make_id, meta_values, now, pdf_url, soup


def meta_dict(page):
    data = {}
    if not page:
        return data
    for tag in page.find_all("meta"):
        key = tag.get("name") or tag.get("property")
        value = tag.get("content")
        if not key or not value:
            continue
        data.setdefault(key, []).append(clean(value))
    return data


def article_record(url, source, section):
    page = soup(get_text(url))
    data = json_ld(page)
    title = first_meta(page, "citation_title", "dc.title", "og:title")
    title = title or clean(data.get("headline"))
    title = title or (clean(page.title.get_text(" ")) if page and page.title else None)
    doi = first_meta(page, "citation_doi", "dc.identifier")
    authors = meta_values(page, "citation_author", "dc.creator")

    if not authors and isinstance(data.get("author"), list):
        authors = [clean(a.get("name")) for a in data["author"] if isinstance(a, dict)]
        authors = [a for a in authors if a]

    return {
        "_id": make_id(source, url=url, doi=doi, title=title),
        "source": source,
        "source_section": section,
        "url": url,
        "canonical_url": first_meta(page, "og:url") or url,
        "title": title,
        "subtitle": first_meta(page, "citation_subtitle"),
        "authors": authors,
        "author_institutions": meta_values(page, "citation_author_institution"),
        "abstract": full_abstract(page),
        "abstract_html": None,
        "journal_or_event": first_meta(page, "citation_journal_title", "dc.source", "og:site_name")
        or section,
        "publisher": first_meta(page, "citation_publisher", "dc.publisher"),
        "article_type": first_meta(page, "citation_article_type", "dc.type"),
        "publication_date": first_meta(
            page,
            "citation_publication_date",
            "citation_online_date",
            "article:published_time",
            "dc.date",
        ),
        "published_online": first_meta(page, "citation_online_date"),
        "published_print": first_meta(page, "citation_publication_date"),
        "doi": doi,
        "pmid": first_meta(page, "citation_pmid"),
        "issn": meta_values(page, "citation_issn"),
        "isbn": meta_values(page, "citation_isbn"),
        "volume": first_meta(page, "citation_volume"),
        "issue": first_meta(page, "citation_issue"),
        "pages": first_meta(page, "citation_firstpage"),
        "first_page": first_meta(page, "citation_firstpage"),
        "last_page": first_meta(page, "citation_lastpage"),
        "keywords": meta_values(page, "citation_keywords", "keywords", "dc.subject"),
        "language": first_meta(page, "citation_language", "dc.language"),
        "pdf_url": pdf_url(page, url),
        "open_access": bool(page and page.find(string=re.compile("open access", re.I))),
        "raw_json_ld": data,
        "raw_meta": meta_dict(page),
        "scraped_at": now(),
    }


def rss_record(item, source, section):
    return {
        "_id": make_id(source, url=item.get("url"), title=item.get("title")),
        "source": source,
        "source_section": section,
        "url": item.get("url"),
        "title": item.get("title"),
        "authors": [],
        "abstract": item.get("abstract"),
        "journal_or_event": section,
        "article_type": None,
        "publication_date": item.get("publication_date"),
        "doi": None,
        "volume": None,
        "issue": None,
        "pages": None,
        "pdf_url": None,
        "open_access": False,
        "scrape_note": "Saved from RSS feed; detail page unavailable.",
        "scraped_at": now(),
    }
