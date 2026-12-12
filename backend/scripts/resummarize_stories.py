"""Rewrite old stories with the current summary prompt (app/services/resummarize.py).

A batch per pipeline run, newest first, until no story summarized before the Dec 2026 prompt
still has its article text. The Chinese is cleared and made again by the translate stage. URLs
(slugs) stay as they are.

Usage (from backend/):
    python -m scripts.resummarize_stories [--limit N]

Skipped when OPENAI_API_KEY is not set.
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime, timezone

from app.config import settings
from app.db import session_scope
from app.logging_config import configure_logging
from app.services.resummarize import resummarize_stories

logger = logging.getLogger(__name__)


def main(argv: list[str] | None = None) -> int:
    configure_logging()
    parser = argparse.ArgumentParser(description="Rewrite old story summaries with the current prompt")
    parser.add_argument("--limit", type=int, default=80)
    args = parser.parse_args(argv)
    key = settings.openai_api_key
    if not key:
        logger.warning("resummarize_stories skipped: OPENAI_API_KEY not set")
        return 0

    from openai import OpenAI

    client = OpenAI(api_key=key.get_secret_value(), timeout=60.0)
    with session_scope() as db:
        result = resummarize_stories(db, client, now=datetime.now(timezone.utc), limit=args.limit)
    print(
        f"Done — rewritten={len(result['stories'])} unusable={result['unusable']} "
        f"failed={result['failed']} cost=${result['cost_usd']}"
    )
    return 1 if result["failed"] and not result["stories"] else 0


if __name__ == "__main__":
    sys.exit(main())
