#!/usr/bin/env python3
"""Scrape https://docs.mistral.ai/models into models.json.

Merges two sources from the models page:
- the sidebar nav ({label, href} pairs), which lists every model page, and
- the lifecycle table, which carries version + API ids + lifecycle dates.

A model that only appears in the nav still gets an entry: its slug doubles
as the API id on Mistral's API.
"""

import json
import re
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

PAGE = "https://docs.mistral.ai/models"
OUT = Path(__file__).parent / "models.json"
SEP = "\x00"  # segment boundary between <code> spans inside one table cell


class TableParser(HTMLParser):
    """Collects the lifecycle table's rows: name, version, api ids, dates."""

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
            # Each API id sits in its own data-code-inline span.
            if ("data-code-inline", "true") in attrs:
                self._cell.append(SEP)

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


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "mistral-models-scraper/1.0"})
    return urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")


def nav_models(html: str) -> dict[str, str]:
    """{slug: display name} for every model page linked on the site."""
    models: dict[str, str] = {}
    for label, href in re.findall(r'\\"label\\":\\"([^"]+)\\",\\"href\\":\\"(/models/[^"]+)\\"', html):
        slug = href.removeprefix("/models/").strip("/")
        if slug:
            models[slug] = label.replace("\\/", "/")
    # Plain hrefs too (models linked outside the nav JSON).
    for href in re.findall(r'href="(/models/[^"#?]+)"', html):
        slug = href.removeprefix("/models/").strip("/")
        if slug and slug not in models:
            models[slug] = slug
    return models


def table_rows(html: str) -> dict[str, dict]:
    """{name: {version, api_ids, dates}} from the lifecycle table."""
    parser = TableParser()
    parser.feed(html)
    info: dict[str, dict] = {}
    for table in parser.tables:
        if len(table) < 2:
            continue
        for row in table:
            if len(row) < 3 or row[0].strip().lower() == "model":
                continue
            cells = [" ".join(c.split()) for c in row]
            info[cells[0]] = {
                "version": cells[1] if len(cells) > 1 else "",
                "api_ids": clean_ids(cells[2]) if len(cells) > 2 else [],
                "deprecation": cells[3] if len(cells) > 3 else "",
                "retirement": cells[4] if len(cells) > 4 else "",
            }
    return info


def clean_ids(cell: str) -> list[str]:
    """API ids from a cell: split on span boundaries, drop empties."""
    return [
        s
        for seg in cell.split(SEP)
        if (s := " ".join(seg.split())) and s != "-"
    ]


def main() -> None:
    html = fetch(PAGE)
    nav = nav_models(html)
    table = table_rows(html)

    models = []
    for slug, name in sorted(nav.items()):
        info = table.get(name, {})
        models.append(
            {
                "slug": slug,
                "name": name,
                "api_ids": info.get("api_ids") or [slug],
                "deprecation": info.get("deprecation", ""),
                "retirement": info.get("retirement", ""),
            }
        )

    doc = {
        "source": PAGE,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "models": models,
    }
    out = Path(__file__).parent / "models.json"
    out.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"wrote {len(models)} models to {out}")


if __name__ == "__main__":
    main()
