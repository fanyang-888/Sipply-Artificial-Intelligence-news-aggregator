"""Submitting every page in the sitemap to IndexNow once (scripts/indexnow_backfill.py)."""

from __future__ import annotations

import json

import httpx

from scripts import indexnow_backfill

SITE = "https://www.sipply.dev"
INDEX = f"""<?xml version="1.0"?><sitemapindex>
<sitemap><loc>{SITE}/sitemaps/pages.xml</loc></sitemap>
<sitemap><loc>{SITE}/sitemaps/stories-0.xml</loc></sitemap></sitemapindex>"""
PAGES = f"<urlset><url><loc>{SITE}/</loc></url><url><loc>{SITE}/zh/about</loc></url></urlset>"
STORIES = f"""<urlset><url><loc>{SITE}/story/old-a</loc></url><url><loc>{SITE}/zh/story/old-a</loc></url>
<url><loc>{SITE}/</loc></url><url><loc>https://elsewhere.example/x</loc></url></urlset>"""


def site(request: httpx.Request) -> httpx.Response:
    body = {"/sitemap.xml": INDEX, "/sitemaps/pages.xml": PAGES, "/sitemaps/stories-0.xml": STORIES}
    return httpx.Response(200, text=body[request.url.path]) if request.url.path in body else httpx.Response(404)


def test_every_page_in_the_sitemap_once_and_only_on_this_site():
    client = httpx.Client(transport=httpx.MockTransport(site))
    assert indexnow_backfill.sitemap_urls(client, site=SITE) == [
        f"{SITE}/", f"{SITE}/zh/about", f"{SITE}/story/old-a", f"{SITE}/zh/story/old-a",
    ]


def test_urls_go_out_in_batches_of_the_protocol_limit():
    sent: list[list[str]] = []

    def engine(request: httpx.Request) -> httpx.Response:
        sent.append(json.loads(request.content)["urlList"])
        return httpx.Response(202)

    urls = [f"{SITE}/story/s{i}" for i in range(5)]
    results = indexnow_backfill.backfill(urls, client=httpx.Client(transport=httpx.MockTransport(engine)), batch=2)
    assert sent == [urls[0:2], urls[2:4], urls[4:5]]
    assert [r["submitted"] for r in results] == [2, 2, 1]
