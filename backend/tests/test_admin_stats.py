"""Admin stats a person can read: story views by title, readers that look like people."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.auth import get_current_user
from app.db import get_db
from app.main import app
from app.models.event import Event


@pytest.fixture
def admin(db):
    app.dependency_overrides[get_db] = lambda: db
    app.dependency_overrides[get_current_user] = lambda: "admin"
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _read(db, device, story="s", days_ago=0, ua=None):
    db.add(Event(device_id=device, type="cluster_viewed", entity_id=story, user_agent=ua,
                 created_at=datetime.now(timezone.utc) - timedelta(days=days_ago, minutes=5)))


def test_engaged_readers_read_twice_or_came_back(db, admin):
    for i in range(5):
        _read(db, f"once-{i}", ua="HeadlessLike/1" if i < 3 else "Chrome/120")  # one page, once
    _read(db, "two-stories", "a", ua="Safari/18"); _read(db, "two-stories", "b", ua="Safari/18")
    _read(db, "came-back", days_ago=0); _read(db, "came-back", days_ago=2)
    db.flush()
    m = admin.get("/api/admin/metrics").json()
    assert m["weekly_engaged_readers"] == 2
    assert m["returning_readers"] == 1
    assert m["single_read_devices"] == 5
    assert m["total_read_events_7d"] == 9
    # What the one-read devices are, commonest first; real readers' browsers are not listed
    assert m["single_read_agents"] == [
        {"user_agent": "HeadlessLike/1", "devices": 3}, {"user_agent": "Chrome/120", "devices": 2},
    ]


class _Redis:
    def __init__(self, hashes):
        self.hashes = hashes

    def hgetall(self, key):
        return self.hashes.get(key, {})

    def get(self, key):
        return None


def test_story_views_name_the_story(db, admin, make_cluster, monkeypatch):
    story = make_cluster(title="OpenAI cuts API prices", slug="openai-cuts-api-prices-1a2b3c4d")
    monkeypatch.setattr("app.cache._get_client", lambda: _Redis({
        "events:cluster_viewed": {str(story.id): "59", "not-a-uuid": "3"},
    }))
    out = admin.get("/api/admin/events").json()
    top = next(s for s in out if s["type"] == "cluster_viewed")["top_entities"]
    assert top[0] == {"entity_id": str(story.id), "count": 59, "title": "OpenAI cuts API prices",
                      "slug": "openai-cuts-api-prices-1a2b3c4d"}
    assert top[1] == {"entity_id": "not-a-uuid", "count": 3}
