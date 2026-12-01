#!/usr/bin/env python3
"""Scrape https://docs.mistral.ai/models into models.json.

Stdlib only (no pip installs) so CI stays dependency-free. Parses the
lifecycle table — the one table on the page that lists every model with
its version, API ids, and deprecation/retirement dates — into a stable,
sorted JSON document.
"""

import json
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

PAGE = "https://docs.mistral.ai/models"
OUT = Path(__file__).parent / "models.json"
SEP = "\x00"  # segment boundary between <code> spans inside one cell


class TableParser(HTMLParser):
    """Collects table rows as lists of cells; <code> spans get boundaries."""

    def __init__(self) -> None:
        super().__init__()
        self.tables: list[list[list[str]]] = []
        self._table: list[list[str]] | None = None
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []
        elif tag == "span" and self._cell is not None:
            # Each API id sits in its own data-code-inline span; use those
            # boundaries to split the ids apart.
            if ("data-code-inline", "true") in attrs:
                self._cell.append(SEP)
        elif tag == "code" and self._cell is not None:
            self._cell.append(SEP)  # boundary between code spans

    def handle_endtag(self, tag: str) -> None:
        if tag == "code" and self._cell is not None:
            self._cell.append(SEP)  # boundary between code spans

    def handle_endtag(self, tag: str) -> None:
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append("".join(self._cell))
            self._cell = None
        elif tag == "tr" and self._row is not None and self._table is not None:
            if self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)


def clean(text: str) -> list[str]:
    """Split a cell's text on SEP boundaries into clean, non-empty segments."""
    return [" ".join(seg.split()) for seg in text.split(SEP) if seg.strip()]


SEP = "\x00"  # segment boundary between <code> spans inside one cell


def clean(text: str) -> list[str]:
    """Split a cell's text on SEP boundaries into clean segments."""
    return [" ".join(seg.split()) for seg in text.split(SEP) if seg.strip()]


SEP = "\x00"  # segment boundary between data-code-inline spans inside one cell


def clean(text: str) -> list[str]:
    """Split a cell's text on SEP boundaries into clean segments."""
    return [" ".join(seg.split()) for seg in text.split(SEP) if seg.strip()]


def parse_table(rows: list[list[str]]) -> list[dict]:
    models = []
    for row in rows:
        if len(row) < 3:
            continue
        name = " ".join(row[0].split())
        api_ids = clean(row[2])
        if not name or not api_ids or name.lower() == "model":
            continue
        models.append(
            {
                "name": name,
                "version": " ".join(row[1].split()),
                "api_ids": api_ids,
                "deprecation": " ".join(row[3].split()) if len(row) > 3 else "",
                "retirement": " ".join(row[4].split()) if len(row) > 4 else "",
                "alternative": " ".join(row[5].split()) if len(row) > 5 else "",
            }
        )
    return models
    models = []
    for row in rows:
        if len(row) < 3:
            continue
        name = " ".join(row[0].split())
        api_ids = clean(row[2])
        if not name or not api_ids or name.lower() == "model":
            continue
        models.append(
            {
                "name": name,
                "version": " ".join(row[1].split()),
                "api_ids": api_ids,
                "deprecation": " ".join(row[3].split()) if len(row) > 3 else "",
                "retirement": " ".join(row[4].split()) if len(row) > 4 else "",
                "alternative": " ".join(row[5].split()) if len(row) > 5 else "",
            }
        )
    return models


def main() -> None:
    req = urllib.request.Request(PAGE, headers={"User-Agent": "mistral-models-scraper/1.0"})
    html = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    parser = TableParser()
    parser.feed(html)

    tables = [t for t in parser.tables if len(t) > 1]
    if not tables:
        raise SystemExit("no model table found on the page")
    # The lifecycle table is the widest one on the page.
    rows = max(tables, key=len)

    doc = {
        "source": PAGE,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "models": parse_table(rows),
    }
    out = Path(__file__).parent / "models.json"
    out.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"wrote {len(doc['models'])} models to {out}")


if __name__ == "__main__":
    main()
