"""Stories summarized before the Dec 2026 prompt are rewritten from their article text."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from app.services import resummarize as R

NOW = datetime(2026, 12, 12, 12, 0, tzinfo=timezone.utc)
OLD = R.NEW_PROMPT_SINCE - timedelta(days=3)  # summarized with the old prompt
BODY = "Mazda said the crash box absorbs nearly twice the energy of a standard design. " * 12

NEW_SUMMARY = {
    "topic_tag": "Research",
    "headline": "Mazda crash box absorbs nearly twice the energy of a standard design",
    "summary": "Mazda said its new crash box absorbs nearly twice the energy of a standard design.",
    "takeaways": ["The design is aimed at small cars."],
    "why_it_matters": "",
    "why_it_matters_pm": "",
    "why_it_matters_dev": "",
    "why_it_matters_students": "",
}


class FakeClient:
    """An OpenAI client that answers every story with ``reply`` and counts the calls."""

    def __init__(self, reply=NEW_SUMMARY):
        self.reply = reply
        self.calls = 0
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    def _create(self, **kwargs):
        self.calls += 1
        if isinstance(self.reply, Exception):
            raise self.reply
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(self.reply)))],
            usage=SimpleNamespace(prompt_tokens=2000, completion_tokens=400),
        )


def _story(make_cluster, make_article, *, summarized_at=OLD, text=BODY, **kw):
    story = make_cluster(title="Mazda crash box", summarized_at=summarized_at, summary="Old generic summary.", **kw)
    make_article(title="Mazda crash box", cleaned_text=text, cluster_id=story.id, organization_name="TechCrunch")
    return story


def test_a_story_from_the_old_prompt_is_rewritten_and_keeps_its_url(db, make_cluster, make_article):
    story = _story(make_cluster, make_article, slug="mazda-crash-box-abcd1234", headline="Old headline")
    db.flush()

    result = R.resummarize_stories(db, FakeClient(), now=NOW, limit=10)

    db.refresh(story)
    assert [s.id for s in result["stories"]] == [story.id]
    assert story.summary == NEW_SUMMARY["summary"]
    assert story.headline == NEW_SUMMARY["headline"]
    assert story.summarized_at >= R.NEW_PROMPT_SINCE  # no longer a candidate
    assert story.slug == "mazda-crash-box-abcd1234"  # the page's address never changes
    assert story.translated_at is None  # the Chinese is redone from the new English


def test_a_story_whose_article_text_was_trimmed_is_left_as_it_is(db, make_cluster, make_article):
    # Text is dropped after 60 days; a rewrite from the excerpt alone would only reword the old lines
    story = _story(make_cluster, make_article, text=None)
    client = FakeClient()
    db.flush()

    result = R.resummarize_stories(db, client, now=NOW, limit=10)

    db.refresh(story)
    assert result["stories"] == [] and client.calls == 0
    assert story.summary == "Old generic summary."


def test_a_story_already_on_the_new_prompt_is_not_touched(db, make_cluster, make_article):
    story = _story(make_cluster, make_article, summarized_at=R.NEW_PROMPT_SINCE + timedelta(hours=1))
    client = FakeClient()
    db.flush()

    assert R.resummarize_stories(db, client, now=NOW, limit=10)["stories"] == []
    assert client.calls == 0
    db.refresh(story)
    assert story.summary == "Old generic summary."


def test_a_failed_call_leaves_the_story_as_it_was_and_the_rest_go_on(db, make_cluster, make_article):
    failing = _story(make_cluster, make_article, first_seen_at=NOW)  # newest: asked first
    fine = _story(make_cluster, make_article, first_seen_at=NOW - timedelta(days=1))
    db.flush()
    client = FakeClient()
    answers = iter([RuntimeError("timeout"), NEW_SUMMARY])
    original = client._create

    def flaky(**kwargs):
        reply = next(answers)
        client.reply = reply
        return original(**kwargs)

    client.chat.completions.create = flaky

    result = R.resummarize_stories(db, client, now=NOW, limit=10)

    db.refresh(failing)
    db.refresh(fine)
    assert [s.id for s in result["stories"]] == [fine.id] and result["failed"] == 1
    assert failing.summary == "Old generic summary." and failing.summarized_at < R.NEW_PROMPT_SINCE  # tried again next run
    assert fine.summary == NEW_SUMMARY["summary"]


def test_an_empty_answer_keeps_the_old_text_and_is_not_asked_again(db, make_cluster, make_article):
    story = _story(make_cluster, make_article)
    db.flush()
    client = FakeClient({"summary": "", "headline": ""})

    first = R.resummarize_stories(db, client, now=NOW, limit=10)
    second = R.resummarize_stories(db, client, now=NOW, limit=10)

    db.refresh(story)
    assert first["stories"] == [] and first["unusable"] == 1
    assert story.summary == "Old generic summary."
    assert client.calls == 1 and second["unusable"] == 0  # marked: not asked again


def test_a_run_rewrites_at_most_the_limit_newest_first(db, make_cluster, make_article):
    stories = [_story(make_cluster, make_article, first_seen_at=NOW - timedelta(days=d)) for d in range(4)]
    db.flush()

    result = R.resummarize_stories(db, FakeClient(), now=NOW, limit=2)

    assert [s.id for s in result["stories"]] == [stories[0].id, stories[1].id]
    left = R.resummarize_stories(db, FakeClient(), now=NOW, limit=10)
    assert [s.id for s in left["stories"]] == [stories[2].id, stories[3].id]  # the next run picks up the rest
