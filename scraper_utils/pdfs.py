import re
from pathlib import Path
from urllib.parse import quote, urljoin

import requests

from .config import HEADERS, PDF_BASE_URL, PDF_DIR, TIMEOUT
from .parsing import clean, meta_values, soup


def safe_filename(value):
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", str(value or "").strip()).strip("_")
    return cleaned[:160] or "paper"


def doi_suffix(doi):
    if not doi or "/" not in doi:
        return None
    return doi.split("/", 1)[1]


def elsevier_pii(doi):
    if not doi or not doi.lower().startswith("10.1016/"):
        return None
    suffix = doi_suffix(doi)
    if not suffix:
        return None
    if not re.match(r"(?i)^s?\d", suffix):
        return None
    return suffix[:1].upper() + suffix[1:]


def springer_pdf_url(doi):
    if not doi:
        return None
    return f"https://link.springer.com/content/pdf/{doi}_reference.pdf"


def generated_pdf_candidates(record):
    candidates = []
    url = record.get("url") or ""
    doi = record.get("doi") or ""
    source = (record.get("source") or "").lower()
    journal = (record.get("journal_or_event") or "").lower()

    if "nature.com/articles/" in url and not url.endswith(".pdf"):
        candidates.append(f"{url}.pdf")

    if "springer" in source or "bmc" in journal or doi.startswith("10.1186/"):
        candidates.append(springer_pdf_url(doi))

    pii = elsevier_pii(doi)
    if pii:
        compact_pii = re.sub(r"[^A-Za-z0-9]+", "", pii)
        encoded_pii = quote(pii, safe="")
        if "lancet" in source or "lancet" in journal:
            candidates.append(f"https://www.thelancet.com/action/showPdf?pii={encoded_pii}")
        if "esmo" in source or "annals of oncology" in journal:
            candidates.append(f"https://www.annalsofoncology.org/action/showPdf?pii={encoded_pii}")
        candidates.append(f"https://www.sciencedirect.com/science/article/pii/{compact_pii}/pdfft")

    return [item for item in candidates if item]


def pdf_candidates(record):
    candidates = []
    if record.get("pdf_url"):
        candidates.append(record["pdf_url"])
    candidates.extend(record.get("pdf_candidates") or [])
    for link in record.get("links") or []:
        if isinstance(link, dict) and link.get("URL"):
            if link.get("content-type") == "application/pdf" or ".pdf" in link["URL"].lower():
                candidates.append(link["URL"])
    candidates.extend(generated_pdf_candidates(record))
    return list(dict.fromkeys(candidates))


def html_pdf_candidates(html, base_url):
    page = soup(html)
    if not page:
        return []

    candidates = [urljoin(base_url, value) for value in meta_values(page, "citation_pdf_url")]
    for link in page.find_all("a", href=True):
        href = link["href"]
        label = (clean(link.get_text(" ")) or "").lower()
        classes = " ".join(link.get("class") or []).lower()
        href_lower = href.lower()
        if ".pdf" in href_lower or "download pdf" in label or label == "pdf" or "pdf" in classes:
            candidates.append(urljoin(base_url, href))

    return list(dict.fromkeys(candidates))


def output_path(record, source_key):
    name = record.get("doi") or record.get("presentation_id") or record.get("title") or record.get("_id")
    return Path(PDF_DIR) / source_key / f"{safe_filename(name)}.pdf"


def pdf_public_url(path):
    relative = Path(path).resolve().relative_to(Path(PDF_DIR).resolve())
    return f"{PDF_BASE_URL}/{'/'.join(relative.parts)}"


def download_record_pdf(record, source_key):
    record["pdf_folder"] = str(Path(PDF_DIR) / source_key)
    record["pdf_folder_url"] = f"{PDF_BASE_URL}/{source_key}"
    if record.get("pdf_path") and Path(record["pdf_path"]).exists():
        record["pdf_downloaded"] = True
        record["pdf_file_url"] = pdf_public_url(record["pdf_path"])
        return record

    candidates = pdf_candidates(record)
    record["pdf_candidates"] = candidates
    if not candidates:
        record["pdf_downloaded"] = False
        record["pdf_download_error"] = record.get("pdf_download_error") or "No PDF candidate URL found."
        return record

    path = output_path(record, source_key)
    path.parent.mkdir(parents=True, exist_ok=True)

    errors = []
    seen = set()
    headers = {**HEADERS, "Accept": "application/pdf,*/*"}
    index = 0
    while index < len(candidates):
        url = candidates[index]
        index += 1
        if url in seen:
            continue
        seen.add(url)
        try:
            response = requests.get(url, headers=headers, timeout=TIMEOUT, stream=True, allow_redirects=True)
            content_type = response.headers.get("content-type", "")
            first_chunk = next(response.iter_content(chunk_size=8192), b"")
            if response.status_code != 200 or b"%PDF" not in first_chunk[:1024] and "application/pdf" not in content_type:
                if "html" in content_type.lower() or first_chunk.lstrip().lower().startswith((b"<!doctype", b"<html")):
                    html_bytes = first_chunk
                    for chunk in response.iter_content(chunk_size=65536):
                        html_bytes += chunk
                        if len(html_bytes) > 1024 * 1024:
                            break
                    html = html_bytes.decode(response.encoding or "utf-8", errors="ignore")
                    for candidate in html_pdf_candidates(html, response.url):
                        if candidate not in seen and candidate not in candidates:
                            candidates.append(candidate)
                    record["pdf_candidates"] = candidates
                errors.append(f"{url} -> {response.status_code} {content_type}".strip())
                continue

            with path.open("wb") as pdf_file:
                pdf_file.write(first_chunk)
                for chunk in response.iter_content(chunk_size=1024 * 256):
                    if chunk:
                        pdf_file.write(chunk)

            record["pdf_url"] = url
            record["pdf_path"] = str(path)
            record["pdf_file_url"] = pdf_public_url(path)
            record["pdf_downloaded"] = True
            record["pdf_download_error"] = None
            return record
        except Exception as exc:
            errors.append(f"{url} -> {exc}")

    record["pdf_downloaded"] = False
    record["pdf_download_error"] = " | ".join(errors[-3:])
    return record
