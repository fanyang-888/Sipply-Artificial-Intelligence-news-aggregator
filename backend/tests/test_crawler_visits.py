"""Crawler visits: the proxy reports them, the admin reads them per crawler."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.api.routes import crawlers
from app.auth import get_current_user
from app.main import app


class FakeRedis:
    def __init__(self):
        self.hashes: dict[str, dict[str, int]] = {}
        self.ttl: dict[str, int] = {}

    def hincrby(self, key, field, n):
        h = self.hashes.setdefault(key, {})
        h[field] = h.get(field, 0) + n

    def expire(self, key, seconds):
        self.ttl[key] = seconds

    def hexists(self, key, field):
        return field in self.hashes.get(key, {})

    def hlen(self, key):
        return len(self.hashes.get(key, {}))

    def hgetall(self, key):
        return {k: str(v) for k, v in self.hashes.get(key, {}).items()}


def _at(monkeypatch, day: str):
    monkeypatch.setattr(crawlers, "utc_today", lambda: datetime.fromisoformat(f"{day}T12:00:00+00:00"))


def test_a_known_crawler_visit_is_counted_for_the_day(monkeypatch):
    redis = FakeRedis()
    monkeypatch.setattr("app.cache._get_client", lambda: redis)
    _at(monkeypatch, "2026-12-11")
    client = TestClient(app)
    for _ in range(2):
        assert client.post("/api/crawler-hits", json={"bot": "gptbot", "kind": "story"}).status_code == 204
    client.post("/api/crawler-hits", json={"bot": "gptbot", "kind": "llms"})
    assert redis.hashes == {"crawl:daily:2026-12-11": {"gptbot|story": 2, "gptbot|llms": 1}}
    assert redis.ttl["crawl:daily:2026-12-11"] == 90 * 86_400


def test_unknown_names_and_kinds_are_dropped(monkeypatch):
    redis = FakeRedis()
    monkeypatch.setattr("app.cache._get_client", lambda: redis)
    client = TestClient(app)
    assert client.post("/api/crawler-hits", json={"bot": "made-up", "kind": "story"}).status_code == 204
    assert client.post("/api/crawler-hits", json={"bot": "gptbot", "kind": "anything"}).status_code == 204
    assert redis.hashes == {}


def test_without_redis_nothing_breaks(monkeypatch):
    monkeypatch.setattr("app.cache._get_client", lambda: None)
    assert TestClient(app).post("/api/crawler-hits", json={"bot": "gptbot", "kind": "story"}).status_code == 204


def test_the_admin_sees_each_crawler_busiest_first(monkeypatch):
    redis = FakeRedis()
    redis.hashes = {
        "crawl:daily:2026-12-09": {"googlebot|story": 5, "claudebot|story": 1},
        "crawl:daily:2026-12-11": {"googlebot|sitemap": 2, "claudebot|llms": 1},
        "crawl:daily:2026-11-01": {"gptbot|story": 9},  # outside the 3 days asked for
    }
    monkeypatch.setattr("app.cache._get_client", lambda: redis)
    _at(monkeypatch, "2026-12-11")
    app.dependency_overrides[get_current_user] = lambda: "admin"
    try:
        out = TestClient(app).get("/api/admin/crawlers?days=3").json()
    finally:
        app.dependency_overrides.clear()
    assert [s["bot"] for s in out] == ["googlebot", "claudebot"]
    google = out[0]
    assert google["total"] == 7
    assert google["by_kind"] == {"story": 5, "sitemap": 2}
    assert google["daily"] == [
        {"date": "2026-12-09", "count": 5}, {"date": "2026-12-10", "count": 0}, {"date": "2026-12-11", "count": 2},
    ]
    assert google["last_seen"] == "2026-12-11"


def test_the_admin_list_needs_a_login():
    assert TestClient(app).get("/api/admin/crawlers").status_code in (401, 403)


def test_the_site_and_the_api_know_the_same_crawlers():
    from pathlib import Path
    import re

    ts = (Path(__file__).resolve().parents[2] / "lib/analytics/crawlers.ts").read_text()
    names = set(re.findall(r'^\s*\["([a-z-]+)", /', ts, re.M))
    kinds_block = ts.split("PAGE_KINDS = [", 1)[1].split("]", 1)[0]
    kinds = set(re.findall(r'"([a-z-]+)"', kinds_block))
    assert names == crawlers.CRAWLERS
    assert kinds == crawlers.PAGE_KINDS


def test_other_bots_are_listed_by_the_name_they_give(monkeypatch):
    redis = FakeRedis()
    monkeypatch.setattr("app.cache._get_client", lambda: redis)
    _at(monkeypatch, "2026-12-11")
    client = TestClient(app)
    for label in ("semrushbot", "semrushbot", "ahrefsbot", "Not a name!"):
        client.post("/api/crawler-hits", json={"bot": "other-bot", "kind": "story", "label": label})
    client.post("/api/crawler-hits", json={"bot": "gptbot", "kind": "story", "label": "ignored"})
    assert redis.hashes["crawl:other:2026-12-11"] == {"semrushbot": 2, "ahrefsbot": 1}

    app.dependency_overrides[get_current_user] = lambda: "admin"
    try:
        out = TestClient(app).get("/api/admin/crawlers?days=1").json()
    finally:
        app.dependency_overrides.clear()
    other = next(s for s in out if s["bot"] == "other-bot")
    assert other["total"] == 4
    assert other["names"] == {"semrushbot": 2, "ahrefsbot": 1}


def test_a_days_other_names_are_capped(monkeypatch):
    redis = FakeRedis()
    monkeypatch.setattr("app.cache._get_client", lambda: redis)
    monkeypatch.setattr(crawlers, "OTHER_NAMES_PER_DAY", 2)
    _at(monkeypatch, "2026-12-11")
    client = TestClient(app)
    for label in ("abot", "bbot", "cbot", "abot"):
        client.post("/api/crawler-hits", json={"bot": "other-bot", "kind": "story", "label": label})
    assert redis.hashes["crawl:other:2026-12-11"] == {"abot": 2, "bbot": 1}
