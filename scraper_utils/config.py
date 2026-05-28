import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]


def load_env_file():
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_env_file()


MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
DB_NAME = os.getenv("MONGO_DB", "scraped_data")
MAX_ITEMS = int(os.getenv("MAX_ITEMS_PER_SOURCE", "20"))
DELAY = float(os.getenv("SCRAPER_DELAY_SECONDS", "1"))
TIMEOUT = float(os.getenv("SCRAPER_TIMEOUT_SECONDS", "20"))
PDF_DIR = Path(os.getenv("PDF_DIR", "pdfs"))
if not PDF_DIR.is_absolute():
    PDF_DIR = BASE_DIR / PDF_DIR
PDF_BASE_URL = os.getenv("PDF_BASE_URL", "/ws/pdfs").rstrip("/")
SPRINGER_API_KEY = os.getenv("SPRINGER_API_KEY")
DEFAULT_ASCO_TOKEN = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJwdWJsaWN0b2tlbiIsIm5hbWUiOiJQdWJsaWNBY2Nlc3MiLCJzY29wZSI6ImFwaS5hc2NvLm9yZy9ncmFwaHFsLnB1YmxpYyIsImNsaWVudF9pZCI6InB1YmxpYyIsImlhdCI6MTc0NDIwNDU1N30.8j0ujB6vatkoI6w5sAnHY-ZjMN9h1bgDqlRe8E_lH2I"
ASCO_TOKEN = os.getenv("ASCO_TOKEN") or DEFAULT_ASCO_TOKEN
ASCO_DOWNLOAD_PDFS = os.getenv("ASCO_DOWNLOAD_PDFS", "false").lower() in {"1", "true", "yes"}
ASCO_MAX_PDFS = int(os.getenv("ASCO_MAX_PDFS", "0"))

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 Chrome/124 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}

AACR_RSS_PAGE = "https://aacrjournals.org/pages/rss"
AACR_JOURNALS = [
    ("Blood Cancer Discovery", "2643-3230"),
    ("Cancer Discovery", "2159-8274"),
    ("Cancer Epidemiology, Biomarkers & Prevention", "1055-9965"),
    ("Cancer Immunology Research", "2326-6066"),
    ("Cancer Prevention Research", "1940-6207"),
    ("Cancer Research", "0008-5472"),
    ("Cancer Research Communications", "2767-9764"),
    ("Clinical Cancer Research", "1078-0432"),
    ("Molecular Cancer Research", "1541-7786"),
    ("Molecular Cancer Therapeutics", "1535-7163"),
]
NATURE_SEARCH_URLS = [
    "https://www.nature.com/search?q=oncology&order=date_desc",
    "https://www.nature.com/search?q=cancer&order=date_desc",
]
ESMO_JOURNALS = [
    ("Annals of Oncology", "0923-7534"),
    ("ESMO Open", "2059-7029"),
    ("Immuno-Oncology and Technology", "2590-0188"),
]
SPRINGER_JOURNALS = [
    ("BMC Cancer", "1471-2407"),
    ("Breast Cancer Research", "1465-542X"),
    ("Cancer Immunology, Immunotherapy", "0340-7004"),
    ("Journal of Cancer Research and Clinical Oncology", "0171-5216"),
    ("Medical Oncology", "1357-0560"),
    ("Targeted Oncology", "1776-2596"),
]

LANCET_JOURNALS = [
    ("The Lancet", "lancet", "0140-6736"),
    ("The Lancet Oncology", "lanonc", "1470-2045"),
    ("The Lancet Haematology", "lanhae", "2352-3026"),
    ("The Lancet Infectious Diseases", "laninf", "1473-3099"),
    ("The Lancet Digital Health", "landig", "2589-7500"),
    ("The Lancet Gastroenterology & Hepatology", "langas", "2468-1253"),
    ("The Lancet Diabetes & Endocrinology", "landia", "2213-8587"),
    ("The Lancet Global Health", "langlo", "2214-109X"),
]

NATURE_JOURNALS = [
    ("Nature", "0028-0836"),
    ("Nature Medicine", "1078-8956"),
    ("Nature Cancer", "2662-1347"),
    ("Nature Reviews Clinical Oncology", "1759-4774"),
]
