"""The browser's user agent on each event.

5,411 "readers" in the week to 2026-12-11 made one read each and almost none
came back: automation that runs the page's script with an ordinary-looking
browser. Storing the user agent shows what it is. Kept 30 days
(app/services/data_retention.py). Additive only.

Revision ID: w4d11_event_user_agent
Revises: w4d10_subscriber_confirmation
Create Date: 2026-12-12
"""

from alembic import op
import sqlalchemy as sa

revision = "w4d11_event_user_agent"
down_revision = "w4d10_subscriber_confirmation"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("events", sa.Column("user_agent", sa.String(300), nullable=True))


def downgrade() -> None:
    op.drop_column("events", "user_agent")
