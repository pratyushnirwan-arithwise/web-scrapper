import importlib

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from run_scrapers import run_all
from scraper_utils.config import PDF_DIR
from scraper_utils.mongo import COLLECTIONS


app = FastAPI(title="Oncology Scraper Tester")
PDF_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/ws/pdfs", StaticFiles(directory=str(PDF_DIR)), name="pdfs")


@app.get("/", response_class=HTMLResponse)
def home():
    return """
    <!doctype html>
    <html lang="en">
      <head>
        <meta charset="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        <title>Oncology Scraper</title>
        <style>
          :root {
            color-scheme: light;
            --bg: #f6f7f9;
            --panel: #ffffff;
            --line: #d8dde6;
            --text: #1f2933;
            --muted: #627083;
            --accent: #176b87;
            --accent-dark: #115268;
            --ok: #167a4a;
            --bad: #a83b32;
          }
          * { box-sizing: border-box; }
          body {
            margin: 0;
            background: var(--bg);
            color: var(--text);
            font: 14px/1.45 Arial, Helvetica, sans-serif;
          }
          header {
            background: var(--panel);
            border-bottom: 1px solid var(--line);
            padding: 18px 24px;
          }
          h1 { margin: 0; font-size: 22px; letter-spacing: 0; }
          main { padding: 20px 24px 32px; }
          .toolbar {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            align-items: end;
            margin-bottom: 16px;
          }
          label {
            display: grid;
            gap: 5px;
            color: var(--muted);
            font-size: 12px;
            font-weight: 700;
            text-transform: uppercase;
          }
          select, input {
            height: 36px;
            min-width: 130px;
            border: 1px solid var(--line);
            border-radius: 6px;
            background: #fff;
            color: var(--text);
            padding: 0 10px;
          }
          button {
            height: 36px;
            border: 1px solid var(--accent);
            border-radius: 6px;
            background: var(--accent);
            color: #fff;
            padding: 0 12px;
            cursor: pointer;
            font-weight: 700;
          }
          button.secondary {
            background: #fff;
            color: var(--accent);
          }
          button:disabled { opacity: 0.6; cursor: wait; }
          .status {
            min-height: 40px;
            margin-bottom: 16px;
            padding: 10px 12px;
            border: 1px solid var(--line);
            border-radius: 6px;
            background: var(--panel);
            color: var(--muted);
            white-space: pre-wrap;
          }
          .table-wrap {
            overflow: auto;
            border: 1px solid var(--line);
            border-radius: 8px;
            background: var(--panel);
          }
          table {
            width: 100%;
            min-width: 980px;
            border-collapse: collapse;
          }
          th, td {
            border-bottom: 1px solid var(--line);
            padding: 10px;
            text-align: left;
            vertical-align: top;
          }
          th {
            position: sticky;
            top: 0;
            background: #eef2f6;
            color: #334155;
            font-size: 12px;
            text-transform: uppercase;
          }
          tr:last-child td { border-bottom: 0; }
          .title { min-width: 260px; font-weight: 700; }
          .abstract { max-width: 360px; color: var(--muted); }
          .mono { font-family: Consolas, monospace; font-size: 12px; word-break: break-all; }
          .pill {
            display: inline-block;
            border-radius: 999px;
            padding: 2px 8px;
            font-size: 12px;
            font-weight: 700;
          }
          .yes { color: var(--ok); background: #e7f6ee; }
          .no { color: var(--bad); background: #fae9e7; }
          a { color: var(--accent-dark); font-weight: 700; }
          @media (max-width: 720px) {
            main, header { padding-left: 14px; padding-right: 14px; }
            .toolbar { align-items: stretch; }
            label, button { width: 100%; }
            select, input { width: 100%; }
          }
        </style>
      </head>
      <body>
        <header>
          <h1>Oncology Scraper Tester</h1>
        </header>
        <main>
          <div class="toolbar">
            <label>Source
              <select id="source">
                <option value="asco">ASCO</option>
                <option value="aacr">AACR</option>
                <option value="nature">Nature</option>
                <option value="lancet">Lancet</option>
                <option value="esmo">ESMO</option>
                <option value="springer">Springer</option>
              </select>
            </label>
            <label>Limit
              <input id="limit" type="number" min="1" max="50" value="2" />
            </label>
            <button id="runSelected">Run Selected</button>
            <button id="runEnabled" class="secondary">Run Enabled</button>
            <button id="refresh" class="secondary">Refresh Records</button>
          </div>
          <div id="status" class="status">Ready. PDFs are served from /ws/pdfs.</div>
          <div class="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Title</th>
                  <th>Journal/Event</th>
                  <th>Date</th>
                  <th>DOI</th>
                  <th>Abstract</th>
                  <th>PDF</th>
                  <th>Saved Path</th>
                </tr>
              </thead>
              <tbody id="rows"></tbody>
            </table>
          </div>
        </main>
        <script>
          const sourceEl = document.getElementById('source');
          const limitEl = document.getElementById('limit');
          const statusEl = document.getElementById('status');
          const rowsEl = document.getElementById('rows');
          const buttons = [...document.querySelectorAll('button')];

          function setBusy(value) {
            buttons.forEach(button => button.disabled = value);
          }

          function text(value) {
            return value === null || value === undefined || value === '' ? '-' : String(value);
          }

          function clip(value, size = 260) {
            const raw = text(value);
            return raw.length > size ? raw.slice(0, size) + '...' : raw;
          }

          function pdfCell(record) {
            if (record.pdf_downloaded && record.pdf_file_url) {
              return `<span class="pill yes">saved</span><br><a href="${record.pdf_file_url}" target="_blank">Open PDF</a>`;
            }
            const err = record.pdf_download_error ? `<div class="mono">${clip(record.pdf_download_error, 180)}</div>` : '';
            return `<span class="pill no">missing</span>${err}`;
          }

          function render(records) {
            if (!records.length) {
              rowsEl.innerHTML = '<tr><td colspan="7">No records found.</td></tr>';
              return;
            }
            rowsEl.innerHTML = records.map(record => `
              <tr>
                <td class="title"><a href="${record.url || '#'}" target="_blank">${text(record.title)}</a></td>
                <td>${text(record.journal_or_event || record.source)}</td>
                <td>${text(record.publication_date || record.scraped_at)}</td>
                <td class="mono">${text(record.doi)}</td>
                <td class="abstract">${clip(record.abstract)}</td>
                <td>${pdfCell(record)}</td>
                <td class="mono">${text(record.pdf_path)}</td>
              </tr>
            `).join('');
          }

          async function loadRecords() {
            const source = sourceEl.value;
            const limit = limitEl.value || 20;
            statusEl.textContent = `Loading ${source} records...`;
            const res = await fetch(`/ws/records?source=${source}&limit=${limit}`);
            const data = await res.json();
            if (data.error) {
              statusEl.textContent = data.error;
              render([]);
              return;
            }
            statusEl.textContent = `Loaded ${data.count} ${source} record(s).`;
            render(data.records || []);
          }

          async function runScraper(source) {
            const limit = limitEl.value || 2;
            setBusy(true);
            statusEl.textContent = source ? `Running ${source}...` : 'Running enabled scrapers...';
            try {
              const url = source ? `/ws/scrape?source=${source}&limit=${limit}` : `/ws/scrape?limit=${limit}`;
              const res = await fetch(url, { method: 'POST' });
              const data = await res.json();
              statusEl.textContent = JSON.stringify(data, null, 2);
              await loadRecords();
            } catch (error) {
              statusEl.textContent = error.message;
            } finally {
              setBusy(false);
            }
          }

          document.getElementById('runSelected').onclick = () => runScraper(sourceEl.value);
          document.getElementById('runEnabled').onclick = () => runScraper('');
          document.getElementById('refresh').onclick = loadRecords;
          sourceEl.onchange = loadRecords;
          loadRecords();
        </script>
      </body>
    </html>
    """


@app.post("/ws/scrape")
def scrape(source: str | None = None, limit: int = Query(2, ge=1, le=50)):
    if not source:
        return {"totals": run_all(limit)}

    try:
        module = importlib.import_module(f"scraper_utils.sources.{source}")
        scraper = module.scrape
    except Exception:
        return {"error": f"Unknown scraper: {source}", "available": sorted(COLLECTIONS)}
    return {"totals": {source: scraper(limit)}}


@app.get("/ws/records")
def records(source: str = "asco", limit: int = Query(20, ge=1, le=100)):
    collection = COLLECTIONS.get(source)
    if collection is None:
        return {"error": f"Unknown source: {source}", "available": sorted(COLLECTIONS)}

    docs = []
    projection = {
        "title": 1,
        "source": 1,
        "doi": 1,
        "url": 1,
        "abstract": 1,
        "journal_or_event": 1,
        "publication_date": 1,
        "pdf_path": 1,
        "pdf_file_url": 1,
        "pdf_folder": 1,
        "pdf_folder_url": 1,
        "pdf_downloaded": 1,
        "pdf_download_error": 1,
        "scraped_at": 1,
    }
    for doc in collection.find({}, projection).sort("scraped_at", -1).limit(limit):
        doc["_id"] = str(doc["_id"])
        docs.append(doc)
    return {"count": len(docs), "records": docs}
