from .http import get_json
from .parsing import clean, html_to_text, make_id, now


def date_parts(item, key):
    try:
        parts = item[key]["date-parts"][0]
        return "-".join(f"{part:02d}" if i else f"{part:04d}" for i, part in enumerate(parts))
    except Exception:
        return None


def crossref_latest(issn, rows):
    data = get_json(
        f"https://api.crossref.org/journals/{issn}/works",
        {
            "filter": "type:journal-article",
            "sort": "published",
            "order": "desc",
            "rows": rows,
        },
    )
    return data.get("message", {}).get("items", [])


def crossref_date(item):
    for key in ["published-online", "published-print", "published"]:
        date = date_parts(item, key)
        if date:
            return date
    return None


def author_record(author):
    return {
        "name": clean(" ".join(filter(None, [author.get("given"), author.get("family")]))),
        "given": clean(author.get("given")),
        "family": clean(author.get("family")),
        "sequence": author.get("sequence"),
        "orcid": author.get("ORCID"),
        "affiliations": [clean(a.get("name")) for a in author.get("affiliation", []) if a.get("name")],
    }


def crossref_record(item, source, section):
    title = clean((item.get("title") or [None])[0])
    doi = item.get("DOI")
    url = item.get("URL")
    author_details = [author_record(author) for author in item.get("author", [])]
    return {
        "_id": make_id(source, url=url, doi=doi, title=title),
        "source": source,
        "source_section": section,
        "url": url,
        "title": title,
        "subtitle": clean((item.get("subtitle") or [None])[0]),
        "authors": [a["name"] for a in author_details if a["name"]],
        "author_details": author_details,
        "abstract": html_to_text(item.get("abstract")),
        "journal_or_event": clean((item.get("container-title") or [section])[0]),
        "short_container_title": clean((item.get("short-container-title") or [None])[0]),
        "article_type": item.get("type"),
        "publication_date": crossref_date(item),
        "published_online": date_parts(item, "published-online"),
        "published_print": date_parts(item, "published-print"),
        "created_date": date_parts(item, "created"),
        "deposited_date": date_parts(item, "deposited"),
        "indexed_date": date_parts(item, "indexed"),
        "doi": doi,
        "prefix": item.get("prefix"),
        "publisher": item.get("publisher"),
        "member": item.get("member"),
        "issn": item.get("ISSN"),
        "issn_type": item.get("issn-type"),
        "isbn": item.get("ISBN"),
        "volume": item.get("volume"),
        "issue": item.get("issue"),
        "pages": item.get("page"),
        "article_number": item.get("article-number"),
        "subjects": item.get("subject", []),
        "language": item.get("language"),
        "license": item.get("license", []),
        "links": item.get("link", []),
        "pdf_url": next((link.get("URL") for link in item.get("link", []) if link.get("content-type") == "application/pdf"), None),
        "open_access": bool(item.get("license")),
        "reference_count": item.get("reference-count"),
        "references": item.get("reference", []),
        "is_referenced_by_count": item.get("is-referenced-by-count"),
        "funders": item.get("funder", []),
        "clinical_trial_numbers": item.get("clinical-trial-number", []),
        "relation": item.get("relation"),
        "update_policy": item.get("update-policy"),
        "score": item.get("score"),
        "raw_crossref": item,
        "scrape_note": "Saved from Crossref metadata.",
        "scraped_at": now(),
    }
