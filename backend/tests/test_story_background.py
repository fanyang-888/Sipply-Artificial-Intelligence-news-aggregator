"""A story's company pages come from Sipply's own headline, and its page lists Sipply's
earlier stories on the same company ("Background")."""

from __future__ import annotations

import os
from datetime import datetime, timedelta, timezone

import pytest

from app.services.entities import story_entities

pytestmark = pytest.mark.skipif(not os.getenv("TEST_DATABASE_URL"), reason="TEST_DATABASE_URL not set — skipping database tests")

T0 = datetime(2026, 12, 9, 17, 0, tzinfo=timezone.utc)


class _Story:
    def __init__(self, headline, source_title):
        self.headline, self.representative_title = headline, source_title


def test_a_name_only_in_the_source_title_does_not_file_the_story_under_that_company():
    story = _Story(
        "Hercules raises $41 million to develop AI-driven software for businesses",
        "Founder who sold Fig to Amazon raises $41M to bring vibe coding to businesses",
    )
    assert story_entities(story) == []


def test_a_company_blog_post_is_filed_by_sipplys_headline():
    story = _Story("Google DeepMind launches Genie 4 for world simulations", "Introducing Genie 4")
    assert [e.slug for e in story_entities(story)] == ["google"]


def test_without_a_headline_the_source_title_is_used():
    assert [e.slug for e in story_entities(_Story(None, "OpenAI ships GPT-6"))] == ["openai"]


@pytest.fixture
def client(db):
    from fastapi.testclient import TestClient

    from app.db import get_db
    from app.main import app

    app.dependency_overrides[get_db] = lambda: db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def _story(make_cluster, headline, days_before, **kw):
    seen = T0 - timedelta(days=days_before)
    return make_cluster(
        title=kw.pop("source_title", headline), headline=headline, headline_zh=f"{headline}（中）",
        first_seen_at=seen, last_seen_at=seen, **kw,
    )


def test_background_lists_earlier_stories_on_the_same_company_oldest_first(client, make_cluster):
    _story(make_cluster, "Anthropic raises $13 billion", 200)
    _story(make_cluster, "Anthropic releases Claude 5", 60)
    _story(make_cluster, "Claude gets a memory feature", 20)
    _story(make_cluster, "OpenAI ships GPT-6", 10)  # another company
    _story(make_cluster, "Anthropic opens a Tokyo office", -3)  # later than the story
    _story(make_cluster, "Anthropic's first model", 500)  # more than a year before
    _story(make_cluster, "Anthropic in the news", 5, title_zh=None)  # not translated: not public
    story = _story(make_cluster, "Anthropic launches Claude Explore", 0)

    body = client.get(f"/api/clusters/{story.id}").json()

    assert [b["title"]["en"] for b in body["background"]] == [
        "Anthropic raises $13 billion", "Anthropic releases Claude 5", "Claude gets a memory feature",
    ]
    first = body["background"][0]
    assert first["title"]["zh"] == "Anthropic raises $13 billion（中）"
    assert first["topic"] == {"slug": "anthropic", "name": "Anthropic"}
    assert first["date"].startswith((T0 - timedelta(days=200)).date().isoformat())
    assert first["slug"]


def test_background_keeps_the_latest_five(client, make_cluster):
    for d in range(10, 80, 10):
        _story(make_cluster, f"Nvidia update {d}", d)
    story = _story(make_cluster, "Nvidia ships a new GPU", 0)
    titles = [b["title"]["en"] for b in client.get(f"/api/clusters/{story.id}").json()["background"]]
    assert titles == [f"Nvidia update {d}" for d in (50, 40, 30, 20, 10)]


def test_no_background_for_a_story_about_no_tracked_company(client, make_cluster):
    _story(make_cluster, "Amazon expands Bedrock", 30)
    story = _story(
        make_cluster, "Hercules raises $41 million", 0,
        source_title="Founder who sold Fig to Amazon raises $41M",
    )
    body = client.get(f"/api/clusters/{story.id}").json()
    assert body["background"] == [] and body["topics"] == []
