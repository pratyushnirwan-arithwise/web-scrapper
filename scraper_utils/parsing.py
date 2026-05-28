import hashlib
import json
import re
from datetime import datetime, timezone
from html import unescape
from urllib.parse import urljoin

try:
    from bs4 import BeautifulSoup
except ImportError:
    BeautifulSoup = None


def now():
    return datetime.now(timezone.utc).isoformat()


def clean(value):
    if value is None:
        return None
    return re.sub(r"\s+", " ", unescape(str(value))).strip() or None


def html_to_text(value):
    if not value:
        return None
    if BeautifulSoup:
        return clean(BeautifulSoup(value, "html.parser").get_text(" "))
    return clean(re.sub(r"<[^>]+>", " ", value))


def make_id(source, url=None, doi=None, title=None):
    raw = "|".join(str(x or "").strip().lower() for x in [source, doi, url, title])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def soup(html):
    return BeautifulSoup(html, "html.parser") if BeautifulSoup else None


def meta_values(page, *names):
    if not page:
        return []
    wanted = {name.lower() for name in names}
    values = []
    for tag in page.find_all("meta"):
        key = (tag.get("name") or tag.get("property") or "").lower()
        if key in wanted and tag.get("content"):
            values.append(clean(tag["content"]))
    return [value for value in values if value]


def first_meta(page, *names):
    values = meta_values(page, *names)
    return values[0] if values else None


def json_ld(page):
    if not page:
        return {}
    for tag in page.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(tag.string or tag.get_text() or "{}")
        except Exception:
            continue
        if isinstance(data, list):
            data = next((x for x in data if isinstance(x, dict)), {})
        if isinstance(data, dict):
            return data
    return {}


def _json_ld_abstract(value):
    if isinstance(value, str):
        return html_to_text(value)
    if isinstance(value, list):
        parts = [_json_ld_abstract(item) for item in value]
        return clean(" ".join(part for part in parts if part))
    if isinstance(value, dict):
        for key in ["abstract", "description"]:
            text = _json_ld_abstract(value.get(key))
            if text:
                return text
    return None


def _section_text(tag):
    if not tag:
        return None
    clone = BeautifulSoup(str(tag), "html.parser") if BeautifulSoup else tag
    for bad in clone.select("script, style, nav, aside, figure, table"):
        bad.decompose()
    text = clone.get_text(" ")
    text = re.sub(r"^\s*(abstract|summary)\s*", "", text, flags=re.I)
    return clean(text)


def _heading_abstract(page):
    for heading in page.find_all(re.compile("^h[1-6]$")):
        label = clean(heading.get_text(" ")) or ""
        if not re.search(r"\b(abstract|summary)\b", label, re.I):
            continue
        parts = []
        for sibling in heading.find_next_siblings():
            if sibling.name and re.match(r"h[1-6]", sibling.name, re.I):
                break
            text = _section_text(sibling)
            if text:
                parts.append(text)
        return clean(" ".join(parts))
    return None


def full_abstract(page):
    if not page:
        return None

    data = json_ld(page)
    text = _json_ld_abstract(data.get("abstract"))
    if text:
        return text

    selectors = [
        "[id*='abstract' i]",
        "[class*='abstract' i]",
        "[aria-labelledby*='abstract' i]",
        "[data-testid*='abstract' i]",
    ]
    for tag in page.select(", ".join(selectors)):
        text = _section_text(tag)
        if text and len(text.split()) >= 20:
            return text

    text = _heading_abstract(page)
    if text:
        return text

    for name in ["citation_abstract", "dc.description"]:
        text = first_meta(page, name)
        if text:
            return text

    text = _json_ld_abstract(data.get("description"))
    if text:
        return text

    return None


def find_links(html, base_url, patterns):
    page = soup(html)
    if page:
        anchors = ((a.get("href"), clean(a.get_text(" "))) for a in page.find_all("a", href=True))
    else:
        anchors = ((m, None) for m in re.findall(r'href=["\']([^"\']+)["\']', html))

    links = []
    for href, label in anchors:
        url = urljoin(base_url, href)
        if any(re.search(pattern, url, re.I) for pattern in patterns):
            links.append((url, label))
    return list(dict.fromkeys(links))


def pdf_url(page, base_url):
    if not page:
        return None
    for value in meta_values(page, "citation_pdf_url"):
        return urljoin(base_url, value)
    for link in page.find_all("a", href=True):
        href = link["href"]
        label = clean(link.get_text(" ")) or ""
        if ".pdf" in href.lower() or label.lower() == "pdf":
            return urljoin(base_url, href)
    return None
