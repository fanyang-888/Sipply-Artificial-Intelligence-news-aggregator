"""Submit every page in the sitemap to IndexNow, once.

The pipeline submits only what each run adds or changes (app/services/indexnow.py), and it
started doing so on 2026-10-16: stories, days and weeks from before then were never submitted,
and Bing Webmaster Tools lists them as "important URLs missing" from IndexNow. This reads the
live sitemap (every story, hub, company, week and day page, in English and Chinese) and sends
it in batches of the protocol's 10,000 URLs.

    python -m scripts.indexnow_backfill --dry-run   # count the URLs, send nothing
    python -m scripts.indexnow_backfill
"""

from __future__ import annotations

import argparse
import logging
import re
from typing import Any

import httpx

from app.services import indexnow

logger = logging.getLogger(__name__)

_LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>")


def _locs(client: httpx.Client, url: str) -> list[str]:
    resp = client.get(url)
    resp.raise_for_status()
    return _LOC.findall(resp.text)


def sitemap_urls(client: httpx.Client, *, site: str = indexnow.SITE_URL) -> list[str]:
    """Every page URL the sitemap index lists, on this site only, in order, once each."""
    pages: list[str] = []
    for child in _locs(client, f"{site}/sitemap.xml"):
        pages += _locs(client, child)
    return [u for u in dict.fromkeys(pages) if u.startswith(f"{site}/") or u == site]


def backfill(urls: list[str], *, client: httpx.Client | None = None, batch: int = indexnow.MAX_URLS) -> list[dict[str, Any]]:
    """Submit ``urls`` in batches; one result per batch (see indexnow.submit)."""
    return [indexnow.submit(urls[i : i + batch], client=client) for i in range(0, len(urls), batch)]


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dry-run", action="store_true", help="count the URLs, send nothing")
    args = parser.parse_args()
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        urls = sitemap_urls(client)
    logger.info("sitemap pages: %d", len(urls))
    if args.dry_run:
        return
    for result in backfill(urls):
        logger.info("indexnow batch: %s", result)


if __name__ == "__main__":
    main()
