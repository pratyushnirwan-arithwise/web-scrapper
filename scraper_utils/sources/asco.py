import re
import time

import requests

from scraper_utils.config import ASCO_MAX_PDFS, ASCO_TOKEN, DELAY, MAX_ITEMS, PDF_BASE_URL, PDF_DIR, TIMEOUT
from scraper_utils.mongo import save
from scraper_utils.parsing import html_to_text, make_id, now

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

try:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
except ImportError:
    SimpleDocTemplate = None


SCRAPER_NAME = "asco"
COLLECTION_NAME = "asco"
GRAPHQL_URL = "https://api.asco.org/graphql2"

HEADERS = {
    "Authorization": ASCO_TOKEN,
    "Content-Type": "application/json",
    "Origin": "https://www.asco.org",
    "Referer": "https://www.asco.org/",
}

MULTI_SEARCH_QUERY = """
query MultiSearch($input: MultiSearchInput!) {
  search(input: $input) {
    result {
      hits {
        presentationId
        title
        abstractNumber
        meetingName
        doi
        cursor {
          uid
          score
          startDate
          dateTimePublished
          sessionTypeWeight
          primaryTrack
          abstractNumber
        }
      }
    }
  }
}
"""

DETAIL_QUERY = """
query getContentById($presentationId: String!) {
  getContentById(input: {presentationId: $presentationId}) {
    result {
      ... on PresentationContentItem {
        title
        abstractNumber
        doi
        body
        sessionTitle
        sessionType
        meetingName
        journalCitation
        authorInstitutionsString
        abstractAuthorsString
      }
    }
  }
}
"""


def asco_post(payload):
    response = requests.post(GRAPHQL_URL, headers=HEADERS, json=payload, timeout=TIMEOUT)
    response.raise_for_status()
    time.sleep(DELAY)
    data = response.json()
    if data.get("errors"):
        raise RuntimeError(data["errors"])
    return data


def search_page(search_after=None):
    return asco_post(
        {
            "operationName": "MultiSearch",
            "variables": {
                "input": {
                    "userInput": "*",
                    "searchAfter": search_after,
                    "sortBy": "Newest",
                    "filters": {
                        "contentTypes": ["Presentation", "Session"],
                        "mediaTypes": ["Abstracts"],
                        "years": [],
                    },
                }
            },
            "query": MULTI_SEARCH_QUERY,
        }
    )


def get_detail(presentation_id):
    return asco_post(
        {
            "operationName": "getContentById",
            "variables": {"presentationId": str(presentation_id)},
            "query": DETAIL_QUERY,
        }
    )


def presentation_url(presentation_id):
    return f"https://www.asco.org/abstracts-presentations/{presentation_id}"


def safe_filename(value):
    return re.sub(r"[^A-Za-z0-9._-]+", "_", str(value).strip()).strip("_") or "abstract"


def download_pdf(page, presentation_id):
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    output_path = PDF_DIR / f"{safe_filename(presentation_id)}-abstract.pdf"
    if output_path.exists() and output_path.stat().st_size > 0:
        return str(output_path)

    page.goto(presentation_url(presentation_id), wait_until="domcontentloaded", timeout=30000)
    try:
        page.wait_for_load_state("networkidle", timeout=10000)
    except Exception:
        pass

    page.locator(
        "button:has-text('Download'), [role='button']:has-text('Download'), .presentations-download-button"
    ).first.click(timeout=15000)
    abstract_button = page.locator(
        ".dropdown-item:has-text('Abstract'), button:has-text('Abstract'), a:has-text('Abstract')"
    ).first

    with page.expect_download(timeout=20000) as download_info:
        abstract_button.click(timeout=15000)
    download_info.value.save_as(str(output_path))
    return str(output_path)


def safe_text(value):
    if value is None:
        return ""
    return str(value).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_asco_pdf(record):
    if SimpleDocTemplate is None:
        raise RuntimeError("ReportLab is not installed. Install with: pip install reportlab")

    output_dir = PDF_DIR / SCRAPER_NAME
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{safe_filename(record.get('presentation_id'))}.pdf"

    doc = SimpleDocTemplate(
        str(pdf_path),
        pagesize=letter,
        rightMargin=35,
        leftMargin=35,
        topMargin=35,
        bottomMargin=35,
    )
    styles = getSampleStyleSheet()
    authors = record.get("authors") or []
    authors = ", ".join(str(author) for author in authors)
    story = [
        Paragraph("<b>ASCO</b>", styles["Heading1"]),
        Spacer(1, 8),
        Paragraph(safe_text(record.get("journal_or_event")), styles["BodyText"]),
        Spacer(1, 20),
        Paragraph(f"<b>Abstract #:</b> {safe_text(record.get('abstract_number'))}", styles["BodyText"]),
        Spacer(1, 12),
        Paragraph(f"<b>Session:</b> {safe_text(record.get('session_type'))}", styles["BodyText"]),
        Spacer(1, 20),
        Paragraph(f"<font size=16><b>{safe_text(record.get('title'))}</b></font>", styles["Title"]),
        Spacer(1, 25),
        Paragraph(f"<b>Authors:</b> {safe_text(authors)}", styles["BodyText"]),
        Spacer(1, 12),
        Paragraph(f"<b>Organizations:</b> {safe_text(record.get('author_institutions'))}", styles["BodyText"]),
        Spacer(1, 20),
        Paragraph(safe_text(record.get("abstract")), styles["BodyText"]),
        Spacer(1, 25),
        Paragraph(f"<b>Track:</b><br/>{safe_text(record.get('session_title'))}", styles["BodyText"]),
        Spacer(1, 20),
        Paragraph(f"<b>Citation:</b><br/>{safe_text(record.get('journal_citation'))}", styles["BodyText"]),
        Spacer(1, 20),
        Paragraph(f"<b>DOI:</b><br/>{safe_text(record.get('doi'))}", styles["BodyText"]),
        Spacer(1, 30),
        Paragraph("This PDF was generated from ASCO abstract metadata.", styles["BodyText"]),
    ]
    doc.build(story)
    return str(pdf_path)


def asco_pdf_url(pdf_path):
    relative = pdf_path.relative_to(PDF_DIR)
    return f"{PDF_BASE_URL}/{'/'.join(relative.parts)}"


def make_record(presentation_id, content, hit=None):
    url = presentation_url(presentation_id)
    title = content.get("title")
    doi = content.get("doi")
    cursor = (hit or {}).get("cursor") or {}
    authors = content.get("abstractAuthorsString")
    if isinstance(authors, str):
        authors = [authors]
    elif not isinstance(authors, list):
        authors = []
    return {
        "_id": make_id("ASCO", url=url, doi=doi, title=title),
        "source": "ASCO",
        "source_section": content.get("meetingName"),
        "url": url,
        "presentation_id": presentation_id,
        "title": title,
        "authors": authors,
        "author_institutions": content.get("authorInstitutionsString"),
        "abstract": html_to_text(content.get("body")),
        "abstract_html": content.get("body"),
        "journal_or_event": content.get("meetingName") or content.get("journalCitation"),
        "article_type": content.get("sessionType"),
        "publication_date": cursor.get("dateTimePublished") or cursor.get("startDate"),
        "published_online": cursor.get("dateTimePublished"),
        "event_start_date": cursor.get("startDate"),
        "doi": doi,
        "abstract_number": content.get("abstractNumber"),
        "session_title": content.get("sessionTitle"),
        "session_type": content.get("sessionType"),
        "primary_track": cursor.get("primaryTrack"),
        "journal_citation": content.get("journalCitation"),
        "pdf_url": None,
        "open_access": True,
        "search_score": cursor.get("score"),
        "search_uid": cursor.get("uid"),
        "raw_asco_hit": hit or {},
        "raw_asco_detail": content,
        "scraped_at": now(),
    }


# ASCO LOGIC: GraphQL search gets latest abstracts; detail query stores full abstract body.
def scrape(limit=MAX_ITEMS):
    saved = 0
    search_after = None
    pdf_count = 0

    while saved < limit:
        hits = search_page(search_after)["data"]["search"]["result"]["hits"]
        if not hits:
            break

        for hit in hits:
            if saved >= limit:
                break
            presentation_id = hit.get("presentationId")
            try:
                content = get_detail(presentation_id)["data"]["getContentById"]["result"]
                record = make_record(presentation_id, content, hit)
                if ASCO_MAX_PDFS != 0 and (ASCO_MAX_PDFS < 0 or pdf_count < ASCO_MAX_PDFS):
                    try:
                        record["pdf_path"] = generate_asco_pdf(record)
                        record["abstract_pdf_path"] = record["pdf_path"]
                        record["pdf_file_url"] = asco_pdf_url(PDF_DIR / SCRAPER_NAME / f"{safe_filename(presentation_id)}.pdf")
                        record["pdf_downloaded"] = True
                        record["abstract_pdf_downloaded"] = True
                        record["pdf_source"] = "generated_from_asco_metadata"
                        record["pdf_download_error"] = None
                        record["abstract_pdf_error"] = None
                        pdf_count += 1
                    except Exception as exc:
                        record["pdf_downloaded"] = False
                        record["abstract_pdf_downloaded"] = False
                        record["pdf_download_error"] = str(exc)
                        record["abstract_pdf_error"] = str(exc)
                save(SCRAPER_NAME, record)
                saved += 1
                print("ASCO saved:", record.get("title"))
            except Exception as exc:
                print("ASCO item failed:", presentation_id, exc)

        search_after = hits[-1].get("cursor")
        if not search_after:
            break

    return saved
