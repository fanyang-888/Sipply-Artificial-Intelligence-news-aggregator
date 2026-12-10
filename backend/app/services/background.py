"""Background for a story page: Sipply's own earlier stories on the same company or model
family (app/services/entities.py), so a reader sees how it got here ("Oct 3: seed round →
Dec 9: Series A"). Nobody else has this list; it is what a single-source page adds to its source.
"""

from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.cluster import Cluster
from app.services.entities import story_entities

BACKGROUND_LIMIT = 5
BACKGROUND_DAYS = 365
# Rows read before the exact match: the hints are loose ("meta" is also in "metadata")
_CANDIDATES = 500


def earlier_stories(db: Session, cluster: Any, *, limit: int = BACKGROUND_LIMIT) -> list[tuple[Any, Any]]:
    """Up to ``limit`` public stories first seen in the year before ``cluster`` that belong to one
    of its companies, oldest first, each with the company it shares (rows of id, slug, headline,
    headline_zh, representative_title, representative_title_zh, first_seen_at)."""
    entities = story_entities(cluster)
    start = getattr(cluster, "first_seen_at", None)
    if not entities or start is None:
        return []
    hints = {h for e in entities for h in e.hints}
    rows = db.execute(
        select(
            Cluster.id, Cluster.slug, Cluster.headline, Cluster.headline_zh,
            Cluster.representative_title, Cluster.representative_title_zh, Cluster.first_seen_at,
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
    wanted = {e.slug: e for e in entities}
    found: list[tuple[Any, Any]] = []
    for row in rows:
        shared = next((e for e in story_entities(row) if e.slug in wanted), None)
        if shared is not None:
            found.append((row, shared))
            if len(found) == limit:
                break
    return found[::-1]
