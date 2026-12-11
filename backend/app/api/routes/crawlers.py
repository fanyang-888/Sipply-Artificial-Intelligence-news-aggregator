"""Crawler visits: which search engines and AI crawlers read Sipply, how often, and what.

POST /api/crawler-hits  {"bot": "gptbot", "kind": "story"}  — sent by the site's proxy
(proxy.ts) after it serves a page to a crawler. Counted per UTC day in Redis:

    crawl:daily:{YYYY-MM-DD}  HASH  "{bot}|{kind}" → count   (90-day TTL)
    crawl:other:{YYYY-MM-DD}  HASH  name an "other-bot" gave itself → count  (90-day TTL,
                              at most OTHER_NAMES_PER_DAY names a day)

Only known names and page kinds are kept, so the hash stays small. The proxy names the
crawler from its user agent, which can be faked: the counts are estimates. GET
/api/admin/crawlers reads them for the admin page.
"""

from __future__ import annotations

import logging
import re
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
OTHER_NAMES_PER_DAY = 300
_LABEL = re.compile(r"^[a-z0-9][a-z0-9._-]{1,39}$")


def daily_key(day: str) -> str:
    return f"crawl:daily:{day}"


def other_key(day: str) -> str:
    return f"crawl:other:{day}"


def utc_today() -> datetime:
    return datetime.now(timezone.utc)


class CrawlerHit(BaseModel):
    bot: str
    kind: str
    label: str | None = None  # for "other-bot": the name it gave itself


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
        day = utc_today().date().isoformat()
        key = daily_key(day)
        client.hincrby(key, f"{hit.bot}|{hit.kind}", 1)
        client.expire(key, DAILY_TTL)
        label = (hit.label or "").strip().lower()
        if hit.bot == "other-bot" and _LABEL.match(label):
            okey = other_key(day)
            # A day's names are capped, so made-up names can't grow the hash without bound
            if client.hexists(okey, label) or client.hlen(okey) < OTHER_NAMES_PER_DAY:
                client.hincrby(okey, label, 1)
                client.expire(okey, DAILY_TTL)
    except Exception as exc:
        logger.debug("crawler-hits: redis error %s", exc)


class CrawlerStats(BaseModel):
    bot: str
    total: int
    by_kind: dict[str, int]        # kind → visits over the period
    daily: list[dict]              # [{date, count}] oldest first, every day of the period
    last_seen: str | None          # last day with a visit
    names: dict[str, int] = {}     # "other-bot" only: the names they gave, busiest 20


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
    other = per_bot.get("other-bot")
    if other is not None:
        names: dict[str, int] = {}
        for d in dates:
            for name, count in (client.hgetall(other_key(d)) or {}).items():
                names[name] = names.get(name, 0) + int(count)
        other.names = dict(sorted(names.items(), key=lambda kv: kv[1], reverse=True)[:20])
    return sorted(per_bot.values(), key=lambda s: s.total, reverse=True)
