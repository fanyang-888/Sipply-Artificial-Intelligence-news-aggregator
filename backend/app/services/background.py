"""Background for a story page: Sipply's own earlier stories on the same thread, so a reader
sees how it got here ("Dec 1: DOJ links Megaspeed to the smuggling case → Dec 8: three men
indicted"). Nobody else has this list; it is what a single-source page adds to its source.

A story qualifies when it belongs to the same company or model family (app/services/entities.py)
**and** its text is close to this story's (TF-IDF, as for related stories). The company alone is
not enough: for Google that is every Google story of the week, recent news rather than background.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.cluster import Cluster
from app.services.entities import story_entities
from app.services.headlines import story_title
from app.services.related import _VECTORIZER, SUMMARY_CHARS

BACKGROUND_LIMIT = 5
BACKGROUND_DAYS = 365
# Cosine similarity of title + start of summary. Set on 156 Dec 2026 stories of four companies:
# from 0.10 up the pairs were one thread (the Jensen Huang saga, the Gemini 4 Hydrogen model);
# between 0.08 and 0.10 about half were other news on the company (a Claude watch app next to an
# office suite). About a third of those stories then have a background.
BACKGROUND_MIN_SIMILARITY = 0.10
# Rows read before the exact match: the hints are loose ("meta" is also in "metadata")
_CANDIDATES = 500


def earlier_stories(db: Session, cluster: Any, *, limit: int = BACKGROUND_LIMIT) -> list[tuple[Any, Any]]:
    """Up to ``limit`` public stories first seen in the year before ``cluster`` that belong to one
    of its companies and are on the same thread (the closest, shown oldest first; one per title),
    each with the company it shares (rows of id, slug, headline, headline_zh,
    representative_title, representative_title_zh, first_seen_at, summary)."""
    entities = story_entities(cluster)
    start = getattr(cluster, "first_seen_at", None)
    if not entities or start is None:
        return []
    hints = {h for e in entities for h in e.hints}
    rows = db.execute(
        select(
            Cluster.id, Cluster.slug, Cluster.headline, Cluster.headline_zh,
            Cluster.representative_title, Cluster.representative_title_zh, Cluster.first_seen_at,
            Cluster.summary,
        )
        .where(
            Cluster.id != cluster.id,
            Cluster.representative_title_zh.isnot(None),  # public (the main listing's rule)
            Cluster.first_seen_at < start,
            Cluster.first_seen_at >= start - timedelta(days=BACKGROUND_DAYS),
            or_(*(col.ilike(f"%{h}%") for h in sorted(hints) for col in (Cluster.headline, Cluster.representative_title))),
        )
        .order_by(Cluster.first_seen_at.desc())
        .limit(_CANDIDATES)
    ).all()
    wanted = {e.slug for e in entities}
    candidates: list[tuple[Any, Any]] = []
    for row in rows:
        shared = next((e for e in story_entities(row) if e.slug in wanted), None)
        if shared is not None:
            candidates.append((row, shared))
    if not candidates:
        return []
    from sklearn.feature_extraction.text import TfidfVectorizer

    def text(story: Any) -> str:
        return f"{story_title(story)}. {(story.summary or '')[:SUMMARY_CHARS]}"

    try:
        matrix = TfidfVectorizer(**_VECTORIZER).fit_transform([text(cluster)] + [text(r) for r, _ in candidates])
    except ValueError:  # every text was stop words
        return []
    sims = (matrix[0] @ matrix[1:].T).toarray().ravel()  # rows are L2-normalized
    ranked = sorted(
        ((float(s), i) for i, s in enumerate(sims) if s >= BACKGROUND_MIN_SIMILARITY),
        key=lambda x: (-x[0], -candidates[x[1]][0].first_seen_at.timestamp()),
    )
    found: list[tuple[Any, Any]] = []
    titles = {story_title(cluster).casefold()}  # the same story picked up twice is listed once
    for _, i in ranked:
        title = story_title(candidates[i][0]).casefold()
        if title not in titles:
            titles.add(title)
            found.append(candidates[i])
            if len(found) == limit:
                break
    return sorted(found, key=lambda pair: pair[0].first_seen_at)
