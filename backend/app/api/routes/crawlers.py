"""Crawler visits: which search engines and AI crawlers read Sipply, how often, and what.

POST /api/crawler-hits  {"bot": "gptbot", "kind": "story"}  — sent by the site's proxy
(proxy.ts) after it serves a page to a crawler. Counted per UTC day in Redis:

    crawl:daily:{YYYY-MM-DD}  HASH  "{bot}|{kind}" → count   (90-day TTL)

Only known names and page kinds are kept, so the hash stays small. The proxy names the
crawler from its user agent, which can be faked: the counts are estimates. GET
/api/admin/crawlers reads them for the admin page.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from pydantic import BaseModel
from fastapi import APIRouter

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["crawlers"])

# Must match lib/analytics/crawlers.ts
CRAWLERS = frozenset({
    "googlebot", "bingbot", "gptbot", "oai-searchbot", "chatgpt-user", "claudebot",
    "claude-searchbot", "claude-user", "perplexitybot", "perplexity-user", "applebot",
    "amazonbot", "meta", "bytespider", "ccbot", "duckduckbot", "yandexbot", "baiduspider",
    "mistral", "other-bot",
})
PAGE_KINDS = frozenset({
    "home", "story", "story-md", "topic", "daily", "weekly", "archive", "radar", "about",
    "sitemap", "robots", "llms", "feed", "mcp", "other",
})

DAILY_TTL = 90 * 86_400


def daily_key(day: str) -> str:
    return f"crawl:daily:{day}"


def utc_today() -> datetime:
    return datetime.now(timezone.utc)


class CrawlerHit(BaseModel):
    bot: str
    kind: str


@router.post("/crawler-hits", status_code=204)
def record_crawler_hit(hit: CrawlerHit) -> None:
    """Count one crawler visit. Always 204; unknown names are dropped, errors swallowed."""
    if hit.bot not in CRAWLERS or hit.kind not in PAGE_KINDS:
        return
    try:
        from app.cache import _get_client

        client = _get_client()
        if client is None:
            return
        key = daily_key(utc_today().date().isoformat())
        client.hincrby(key, f"{hit.bot}|{hit.kind}", 1)
        client.expire(key, DAILY_TTL)
    except Exception as exc:
        logger.debug("crawler-hits: redis error %s", exc)


class CrawlerStats(BaseModel):
    bot: str
    total: int
    by_kind: dict[str, int]        # kind → visits over the period
    daily: list[dict]              # [{date, count}] oldest first, every day of the period
    last_seen: str | None          # last day with a visit


def crawler_stats(client, days: int) -> list[CrawlerStats]:
    """Visits per crawler over the last ``days`` UTC days (today included), busiest first."""
    today = utc_today().date()
    dates = [(today - timedelta(days=i)).isoformat() for i in range(days - 1, -1, -1)]
    per_bot: dict[str, CrawlerStats] = {}
    for d in dates:
        for field, count in (client.hgetall(daily_key(d)) or {}).items():
            bot, _, kind = field.partition("|")
            s = per_bot.get(bot) or CrawlerStats(
                bot=bot, total=0, by_kind={}, daily=[{"date": x, "count": 0} for x in dates], last_seen=None
            )
            per_bot[bot] = s
            n = int(count)
            s.total += n
            s.by_kind[kind] = s.by_kind.get(kind, 0) + n
            s.daily[dates.index(d)]["count"] += n
            s.last_seen = d
    return sorted(per_bot.values(), key=lambda s: s.total, reverse=True)
