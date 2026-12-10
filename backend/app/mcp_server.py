"""Sipply as an MCP server: AI assistants (Claude, ChatGPT, Cursor, ...) can read the news directly.

Public, read-only and without login, served at ``/mcp`` (www.sipply.dev/mcp proxies here).
Every tool answers from the same cached data as the website and links each story to its page,
so an assistant can cite it. Like the public API, nothing here measures Sipply itself (ADR 6):
no scores, coverage gaps or citation counts.
"""

from __future__ import annotations

import re
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.types import Icon, ToolAnnotations
from pydantic import Field

SITE = "https://www.sipply.dev"
MAX_STORIES = 20
MAX_TOPICS = 12

Lang = Literal["en", "zh"]

# Argument descriptions: assistants pick and fill tools from these
LangArg = Annotated[Lang, Field(description='Language of the titles, summaries and links: "en" (English) or "zh" (Simplified Chinese).')]

# The site's own logo (app/icon.svg, app/icon.png); also in server.json for the MCP Registry
ICONS = [
    Icon(src=f"{SITE}/icon.svg", mime_type="image/svg+xml", sizes=["any"]),
    Icon(src=f"{SITE}/icon.png", mime_type="image/png", sizes=["1254x1254"]),
]

# Every tool only reads Sipply's own published stories
READ_ONLY = ToolAnnotations(read_only_hint=True, destructive_hint=False, idempotent_hint=True, open_world_hint=False)

mcp = MCPServer(
    name="Sipply",
    title="Sipply — AI news, simply",
    description="Daily AI news stories merged from many sources, with summaries, why each matters, and a Trend Radar.",
    instructions=(
        "Sipply publishes AI news as stories: each one merges the coverage of the same event from many "
        "sources, with a short summary and why it matters. Use today_news for what is happening now, "
        "search_stories for a company, model or subject, get_story for the full story and its sources, and "
        "trend_radar for topics people are discussing. Link the story url when you use a story."
    ),
    website_url=SITE,
    icons=ICONS,
    version="1.1.0",
)


# ── Where the data comes from (the website's own cached builders) ───────────


def load_digest() -> dict[str, Any]:
    from app.api.routes.digest import _CACHE_KEY, _build_digest
    from app.cache import cache_get, cache_set
    from app.db import SessionLocal

    digest = cache_get(_CACHE_KEY)
    if digest is None:
        with SessionLocal() as db:
            digest = _build_digest(db)
        cache_set(_CACHE_KEY, digest)
    return digest


def load_search(query: str, limit: int) -> list[dict[str, Any]]:
    from app.api.routes.search import search
    from app.db import SessionLocal

    with SessionLocal() as db:
        res = search(q=query, topic_tags="", limit=limit, offset=0, sort_by="date", db=db)
    return [row.model_dump(mode="json") for row in res.clusters]


def load_story(slug: str) -> dict[str, Any] | None:
    from app.api.mappers import cluster_to_response
    from app.api.routes.clusters import _by_slug
    from app.db import SessionLocal

    with SessionLocal() as db:
        cluster = _by_slug(db, slug)
        if cluster is None or cluster.representative_title_zh is None:
            return None
        return cluster_to_response(cluster).model_dump(mode="json")


def load_radar() -> dict[str, Any]:
    from app.api.routes.radar import _CACHE_KEY, build_radar
    from app.cache import cache_get, cache_set
    from app.db import SessionLocal

    key = _CACHE_KEY.format(limit=MAX_TOPICS)  # the homepage radar's cache entry
    data = cache_get(key)
    if data is None:
        with SessionLocal() as db:
            data = build_radar(db, limit=MAX_TOPICS)
        cache_set(key, data)
    return data


# ── Shaping: short, citable, in the reader's language ───────────────────────


def story_url(slug: str, lang: Lang) -> str:
    return f"{SITE}{'/zh' if lang == 'zh' else ''}/story/{slug}"


def _pick(value: dict[str, Any] | None, lang: Lang) -> str:
    if not value:
        return ""
    return (value.get("zh") if lang == "zh" else None) or value.get("en") or ""


def story_brief(c: dict[str, Any], lang: Lang) -> dict[str, Any]:
    """A story from the digest or story endpoint, cut to what an assistant needs to answer."""
    return {
        "title": _pick(c.get("title"), lang),
        "summary": _pick(c.get("summary"), lang),
        "why_it_matters": _pick(c.get("whyItMatters"), lang),
        "topic": c.get("topicTag"),
        "updated": c.get("lastSeenAt"),
        "source_count": c.get("sourceCount"),
        "url": story_url(c["slug"], lang),
    }


def archive_brief(row: dict[str, Any], lang: Lang) -> dict[str, Any]:
    zh = lang == "zh"
    return {
        "title": (row.get("title_zh") if zh else None) or row["title"],
        "summary": (row.get("summary_zh") if zh else None) or row.get("summary") or "",
        "topic": row.get("topicTag"),
        "updated": row.get("lastSeenAt"),
        "sources": row.get("sourceNames", []),
        "url": story_url(row.get("slug") or row["id"], lang),
    }


_STORY_PATH = re.compile(r"/story/([^/?#]+)")


def slug_from(story: str) -> str:
    """A story's slug from its slug or any Sipply story URL (English or Chinese)."""
    m = _STORY_PATH.search(story)
    return (m.group(1) if m else story).strip().strip("/").lower()


# ── Tools ────────────────────────────────────────────────────────────────────


@mcp.tool(title="Today's AI news", annotations=READ_ONLY)
def today_news(lang: LangArg = "en") -> dict[str, Any]:
    """Today's most important AI news on Sipply: the lead story and the other top stories,
    each with a summary, why it matters and a link. lang: "en" or "zh" (Chinese)."""
    digest = load_digest()
    stories = ([digest["featured"]] if digest.get("featured") else []) + list(digest.get("topClusters") or [])
    return {"date": digest.get("date"), "stories": [story_brief(c, lang) for c in stories]}


@mcp.tool(title="Search AI news stories", annotations=READ_ONLY)
def search_stories(
    query: Annotated[str, Field(description='Words to look for in story titles and summaries, e.g. "OpenAI" or "open-source models". Empty for the latest stories.')] = "",
    limit: Annotated[int, Field(description="How many stories to return, newest first: 1 to 20 (larger values give 20).")] = 10,
    lang: LangArg = "en",
) -> dict[str, Any]:
    """Find Sipply stories whose title or summary mentions the query (a company, model, product or
    subject, e.g. "OpenAI" or "open-source models"), newest first. An empty query lists the latest
    stories. limit: 1–20."""
    limit = max(1, min(limit, MAX_STORIES))
    rows = load_search(query.strip()[:200], limit)
    return {"query": query, "stories": [archive_brief(r, lang) for r in rows]}


@mcp.tool(title="Get one AI news story", annotations=READ_ONLY)
def get_story(
    story: Annotated[str, Field(description='The story\'s slug or its Sipply URL, as returned by today_news or search_stories, e.g. "https://www.sipply.dev/story/openai-ships-a-model-1a2b3c4d".')],
    lang: LangArg = "en",
) -> dict[str, Any]:
    """One Sipply story in full: summary, key takeaways, why it matters and every source article.
    story: the story's slug or its Sipply URL (from today_news or search_stories)."""
    data = load_story(slug_from(story))
    if data is None:
        return {"error": f"No Sipply story found for {story!r}. Use search_stories to find one."}
    out = story_brief(data, lang)
    out["takeaways"] = [t for t in (_pick(x, lang) for x in data.get("takeaways") or []) if t]
    out["sources"] = [
        {"title": a["title"], "outlet": a.get("sourceName"), "url": a["url"], "published": a.get("publishedAt")}
        for a in data.get("articles") or []
    ]
    return out


@mcp.tool(title="AI Trend Radar", annotations=READ_ONLY)
def trend_radar(
    limit: Annotated[int, Field(description="How many topics to return, strongest first: 1 to 12 (larger values give 12).")] = 10,
    lang: LangArg = "en",
) -> dict[str, Any]:
    """AI topics people are discussing right now on Hacker News, Bluesky, YouTube, GitHub and in the
    news (Sipply's Trend Radar), strongest first, with whether each is rising and a link to the
    Sipply story when there is one. limit: 1–12."""
    data = load_radar()
    limit = max(1, min(limit, MAX_TOPICS))
    zh = lang == "zh"
    topics = []
    for t in (data.get("topics") or [])[:limit]:
        cov = t.get("coverage") or {}
        topics.append(
            {
                "topic": (t.get("labelZh") if zh else None) or t["label"],
                "summary": (t.get("summaryZh") if zh else None) or t.get("summaryEn") or "",
                "momentum": t.get("momentum"),
                "posts": t.get("signalCount"),
                "story_url": story_url(cov["slug"], lang) if cov.get("slug") else None,
            }
        )
    return {
        "generated": data.get("generatedAt"),
        "window_days": data.get("windowDays"),
        "topics": topics,
        "radar_url": f"{SITE}{'/zh' if zh else ''}/radar",
    }


# Mounted by app.main; stateless + plain JSON so any client (and the Vercel proxy) can use it
mcp_http_app = mcp.streamable_http_app(
    streamable_http_path="/mcp",
    json_response=True,
    stateless_http=True,
    # Public data on a public host: no DNS-rebinding guard (it only applies to localhost servers)
    host="0.0.0.0",
)
