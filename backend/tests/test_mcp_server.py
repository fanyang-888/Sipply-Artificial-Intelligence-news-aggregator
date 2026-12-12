"""Sipply's MCP endpoint: POST /mcp, the way an AI assistant calls it.

The protocol tests stub the data loaders; the last tests (need TEST_DATABASE_URL) read real rows.
"""

from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app import mcp_server

HEADERS = {"Accept": "application/json, text/event-stream", "Content-Type": "application/json"}

STORY = {
    "slug": "openai-ships-a-model-1a2b3c4d",
    "title": {"en": "OpenAI ships a model", "zh": "OpenAI 发布模型"},
    "summary": {"en": "It is faster.", "zh": "它更快。"},
    "whyItMatters": {"en": "Cheaper agents.", "zh": "智能体更便宜。"},
    "takeaways": [{"en": "Twice as fast", "zh": "快一倍"}],
    "topicTag": "Model Release",
    "lastSeenAt": "2026-12-09T08:00:00Z",
    "sourceCount": 2,
    "clusterScore": 91.5,
    "articles": [
        {"id": "a1", "title": "OpenAI launches", "url": "https://news.test/a", "sourceName": "TechCrunch",
         "publishedAt": "2026-12-09T07:00:00Z", "excerpt": None},
    ],
}


@pytest.fixture(scope="module")
def _client():
    """One app lifespan for the module: the MCP session manager starts once per process."""
    import app.main

    real = app.main._run_startup_migrations
    app.main._run_startup_migrations = lambda: None
    try:
        with TestClient(app.main.app) as c:
            yield c
    finally:
        app.main._run_startup_migrations = real


@pytest.fixture
def client(_client, monkeypatch):
    monkeypatch.setattr(mcp_server, "load_digest", lambda: {"date": "2026-12-09", "featured": STORY, "topClusters": []})
    monkeypatch.setattr(mcp_server, "load_story", lambda slug: STORY if slug == STORY["slug"] else None)
    monkeypatch.setattr(mcp_server, "load_search", lambda q, limit: [
        {"id": "x", "slug": "s1", "title": f"About {q}", "title_zh": None, "summary": "S", "topicTag": None,
         "lastSeenAt": None, "sourceNames": ["arXiv"], "clusterScore": 10.0}
    ][:limit])
    monkeypatch.setattr(mcp_server, "load_radar", lambda: {"generatedAt": "g", "windowDays": 14, "topics": [
        {"label": "Agents", "labelZh": "智能体", "summaryEn": "Busy.", "momentum": "rising", "signalCount": 40,
         "score": 88.0, "coverage": {"status": "covered", "slug": "s1"}},
        {"label": "Robots", "summaryEn": "", "momentum": "new", "signalCount": 5, "score": 20.0, "coverage": None},
    ]})
    return _client


def rpc(client, method, params=None, id=1):
    body = {"jsonrpc": "2.0", "id": id, "method": method, "params": params or {}}
    r = client.post("/mcp", headers=HEADERS, json=body)
    assert r.status_code == 200, r.text
    return r.json()


def call(client, name, **arguments):
    res = rpc(client, "tools/call", {"name": name, "arguments": arguments})["result"]
    assert not res.get("isError"), res
    return res.get("structuredContent") or json.loads(res["content"][0]["text"])


def test_an_assistant_can_connect_and_see_the_tools(client):
    init = rpc(client, "initialize", {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"},
    })
    assert init["result"]["serverInfo"]["name"] == "Sipply"
    names = {t["name"] for t in rpc(client, "tools/list", id=2)["result"]["tools"]}
    assert names == {"today_news", "search_stories", "get_story", "trend_radar"}


def test_today_news_links_every_story(client):
    out = call(client, "today_news")
    assert out["stories"][0]["title"] == "OpenAI ships a model"
    assert out["stories"][0]["url"] == "https://www.sipply.dev/story/openai-ships-a-model-1a2b3c4d"


def test_chinese_readers_get_chinese_text_and_links(client):
    story = call(client, "today_news", lang="zh")["stories"][0]
    assert story["title"] == "OpenAI 发布模型"
    assert story["url"] == "https://www.sipply.dev/zh/story/openai-ships-a-model-1a2b3c4d"


def test_a_story_can_be_fetched_by_its_url(client):
    out = call(client, "get_story", story="https://www.sipply.dev/zh/story/openai-ships-a-model-1a2b3c4d?x=1")
    assert out["takeaways"] == ["Twice as fast"]
    assert out["sources"][0] == {"title": "OpenAI launches", "outlet": "TechCrunch", "url": "https://news.test/a",
                                 "published": "2026-12-09T07:00:00Z"}


def test_an_unknown_story_says_how_to_find_one(client):
    assert "search_stories" in call(client, "get_story", story="nope")["error"]


def test_search_passes_the_query_and_caps_the_count(client):
    out = call(client, "search_stories", query="Anthropic", limit=500)
    assert out["stories"][0]["title"] == "About Anthropic"
    assert out["stories"][0]["url"] == "https://www.sipply.dev/story/s1"


def test_radar_links_covered_topics(client):
    topics = call(client, "trend_radar")["topics"]
    assert topics[0]["story_url"] == "https://www.sipply.dev/story/s1"
    assert topics[1]["story_url"] is None


def test_no_self_assessment_reaches_an_assistant(client):
    """ADR 6: scores and coverage status stay behind the admin login."""
    blob = json.dumps([call(client, "today_news"), call(client, "get_story", story=STORY["slug"]),
                       call(client, "search_stories"), call(client, "trend_radar")])
    for word in ("score", "91.5", "88.0", "covered", "coverage"):
        assert word not in blob


# ── Real data (TEST_DATABASE_URL) ────────────────────────────────────────────


@pytest.fixture
def real_session(db, monkeypatch):
    """Point the loaders' SessionLocal at the test transaction."""
    import app.db

    class _Session:
        def __enter__(self):
            return db

        def __exit__(self, *exc):
            return False

    monkeypatch.setattr(app.db, "SessionLocal", lambda: _Session())


def test_search_reads_translated_stories(db, real_session, make_cluster):
    make_cluster(title="Anthropic releases a model", slug="anthropic-releases-a-model-aaaa1111")
    make_cluster(title="Anthropic draft", title_zh=None)
    rows = mcp_server.load_search("Anthropic", 10)
    assert [r["title"] for r in rows] == ["Anthropic releases a model"]


def test_story_loads_by_slug_and_hides_untranslated(db, real_session, make_cluster):
    make_cluster(title="Gemini update", slug="gemini-update-bbbb2222")
    make_cluster(title="Draft", title_zh=None, slug="draft-cccc3333")
    assert mcp_server.load_story("gemini-update-bbbb2222")["title"]["en"] == "Gemini update"
    assert mcp_server.load_story("draft-cccc3333") is None


# ── The official MCP Registry entry (server.json at the repo root) ───────────


def test_registry_entry_matches_the_server():
    """server.json is what `mcp-publisher publish` sends; it must name this server's URL and version."""
    from pathlib import Path

    entry = json.loads((Path(__file__).resolve().parents[2] / "server.json").read_text())
    assert entry["remotes"] == [{"type": "streamable-http", "url": f"{mcp_server.SITE}/mcp"}]
    assert entry["version"] == mcp_server.mcp.version
    assert len(entry["description"]) <= 100  # the registry rejects longer ones
    assert entry["icons"] == [
        {"src": i.src, "mimeType": i.mime_type, "sizes": i.sizes} for i in mcp_server.ICONS
    ]


def test_every_tool_is_marked_read_only_and_documents_each_argument(client):
    """Assistants choose and fill tools from these descriptions."""
    tools = rpc(client, "tools/list")["result"]["tools"]
    for tool in tools:
        assert tool["annotations"]["readOnlyHint"] is True, tool["name"]
        assert tool["annotations"]["destructiveHint"] is False, tool["name"]
        assert tool.get("title"), tool["name"]
        for name, prop in tool["inputSchema"]["properties"].items():
            assert prop.get("description"), f"{tool['name']}.{name}"


def test_the_server_shows_the_sipply_icon(client):
    init = rpc(client, "initialize", {
        "protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"},
    })
    srcs = [i["src"] for i in init["result"]["serverInfo"]["icons"]]
    assert "https://www.sipply.dev/icon.svg" in srcs
