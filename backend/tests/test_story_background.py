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


SMUGGLING = "Megaspeed diverted Nvidia GPUs to China in a chip smuggling case"


def test_background_lists_earlier_stories_on_the_same_thread_oldest_first(client, make_cluster):
    _story(make_cluster, "Nvidia bans Megaspeed from AI chip sales over smuggling", 40, summary=SMUGGLING)
    _story(make_cluster, "DOJ links Megaspeed to the Nvidia chip smuggling case", 12, summary=SMUGGLING)
    _story(make_cluster, "Nvidia reports quarterly revenue of $60 billion", 8, summary="Data center sales grew.")  # same company, other news
    _story(make_cluster, "AMD links Megaspeed to chip smuggling", 6, summary=SMUGGLING)  # another company
    _story(make_cluster, "Nvidia chip smuggling: Megaspeed founder arrested", -3, summary=SMUGGLING)  # later than the story
    _story(make_cluster, "Nvidia first flagged Megaspeed chip smuggling", 500, summary=SMUGGLING)  # more than a year before
    _story(make_cluster, "Nvidia Megaspeed smuggling hearing", 5, summary=SMUGGLING, title_zh=None)  # not public
    story = _story(make_cluster, "Three men indicted for diverting Nvidia GPUs to Megaspeed", 0, summary=SMUGGLING)

    body = client.get(f"/api/clusters/{story.id}").json()

    assert [b["title"]["en"] for b in body["background"]] == [
        "Nvidia bans Megaspeed from AI chip sales over smuggling",
        "DOJ links Megaspeed to the Nvidia chip smuggling case",
    ]
    first = body["background"][0]
    assert first["title"]["zh"] == "Nvidia bans Megaspeed from AI chip sales over smuggling（中）"
    assert first["topic"] == {"slug": "nvidia", "name": "Nvidia"}
    assert first["date"].startswith((T0 - timedelta(days=40)).date().isoformat())
    assert first["slug"]


def test_background_keeps_the_five_closest_and_lists_a_repeated_title_once(client, make_cluster):
    for d in range(10, 80, 10):
        _story(make_cluster, f"Nvidia Megaspeed smuggling update {d}", d, summary=SMUGGLING)
    _story(make_cluster, "Nvidia Megaspeed smuggling update 10", 3, summary=SMUGGLING)  # the same story, picked up twice
    story = _story(make_cluster, "Nvidia Megaspeed smuggling indictment", 0, summary=SMUGGLING)
    titles = [b["title"]["en"] for b in client.get(f"/api/clusters/{story.id}").json()["background"]]
    assert len(titles) == 5 and len(set(titles)) == 5


def test_no_background_for_a_story_about_no_tracked_company(client, make_cluster):
    _story(make_cluster, "Amazon expands Bedrock", 30)
    story = _story(
        make_cluster, "Hercules raises $41 million", 0,
        source_title="Founder who sold Fig to Amazon raises $41M",
    )
    body = client.get(f"/api/clusters/{story.id}").json()
    assert body["background"] == [] and body["topics"] == []
