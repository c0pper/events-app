"""Initial migration (foundation only)

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-16
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS postgis")


def downgrade() -> None:
    # Keep PostGIS installed; other services may still depend on it.
    return None
