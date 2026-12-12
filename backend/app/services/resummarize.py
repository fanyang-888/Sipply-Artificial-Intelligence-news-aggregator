"""Rewrite old stories with the current summary prompt.

The Dec 2026 prompt (#157) reads the article text and leaves a section empty rather than fill
it with a line that would fit any story. Stories summarized before it still carry the old
generic lines. This rewrites them, a few per pipeline run, newest first, until none are left.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.models.article import Article
from app.models.cluster import Cluster
from app.services.summarization import _apply_cluster_summary, summarize_cluster

logger = logging.getLogger(__name__)

# Stories summarized before this used the old prompt (#157 reached production on 2026-12-10)
NEW_PROMPT_SINCE = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)
# A body of about 60 words, what the prompt needs to say more than the old summary did. Article
# text is dropped after 60 days (data_retention.py); older stories have only an excerpt.
MIN_TEXT_CHARS = 400


def resummarize_stories(db: Session, client: Any, *, now: datetime, limit: int = 40) -> dict[str, Any]:
    """Rewrite up to ``limit`` stories from the old prompt, newest first. Returns the rewritten
    stories (their Chinese is cleared, to be translated again) and the cost in USD."""
    stories = list(
        db.execute(
            select(Cluster)
            .where(
                Cluster.summarized_at.is_not(None),
                Cluster.summarized_at < NEW_PROMPT_SINCE,
                exists().where(Article.cluster_id == Cluster.id, func.length(Article.cleaned_text) >= MIN_TEXT_CHARS),
                ~Cluster.meta.has_key("resummarize_tried"),
            )
            .order_by(Cluster.first_seen_at.desc().nullslast())
            .limit(limit)
        ).scalars().all()
    )
    rewritten: list[Cluster] = []
    unusable = failed = 0
    cost = 0.0
    for story in stories:
        articles = list(
            db.execute(
                select(Article).where(Article.cluster_id == story.id).order_by(Article.signal_score.desc().nullslast())
            ).scalars().all()
        )
        try:
            data, call_cost = summarize_cluster(client, story, articles)
        except Exception:
            logger.exception("resummarize: story id=%s failed", story.id)
            failed += 1  # not marked: a transient error is retried next run
            continue
        cost += call_cost
        if not (data.get("summary") or "").strip():
            # Nothing usable: keep what the page has, and don't ask again
            story.meta = {**(story.meta or {}), "resummarize_tried": True}
            unusable += 1
            continue
        _apply_cluster_summary(story, data)
        story.translated_at = None
        rewritten.append(story)
    db.flush()
    logger.info("resummarize: rewritten=%d unusable=%d failed=%d cost=$%.4f", len(rewritten), unusable, failed, cost)
    return {"stories": rewritten, "unusable": unusable, "failed": failed, "cost_usd": round(cost, 5)}
