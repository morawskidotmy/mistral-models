# mistral-models

A daily-scraped, machine-readable list of every model published on
[docs.mistral.ai/models](https://docs.mistral.ai/models) — name, version,
API ids, and deprecation/retirement dates.

## Files

- **`models.json`** — the scraped catalog, refreshed daily by CI:

  ```json
  {
    "source": "https://docs.mistral.ai/models",
    "updated_at": "2026-12-01T13:35:54+00:00",
    "models": [
      {
        "name": "Codestral",
        "version": "25.08",
        "api_ids": ["codestral-2508", "codestral-latest"],
        "deprecation": "Nov 30, 2026",
        "retirement": "Dec 31, 2026",
        "alternative": "-"
      }
    ]
  }
  ```

- **`scraper.py`** — stdlib-only scraper (`urllib` + `html.parser`, no pip
  installs). Fetches the models page, parses the lifecycle table, and writes
  `models.json`.

## Consuming it

Fetch the raw file — no auth needed for a public repo:

```sh
curl -fsSL https://raw.githubusercontent.com/morawskidotmy/mistral-models/main/models.json
```

## Manual run

```sh
python3 scraper.py   # re-fetches the page and rewrites models.json
```
