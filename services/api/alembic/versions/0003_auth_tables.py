"""Auth tables and token versioning

Revision ID: 0003_auth_tables
Revises: 0002_domain_tables
Create Date: 2026-12-16
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

revision: str = "0003_auth_tables"
down_revision: str | None = "0002_domain_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("token_version", sa.Integer(), nullable=False, server_default="0"),
    )
    op.create_index("uq_users_email_lower", "users", [sa.text("lower(email)")], unique=True)

    op.create_table(
        "auth_providers",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider", "subject", name="uq_auth_providers_provider_subject"),
        sa.UniqueConstraint("user_id", "provider", name="uq_auth_providers_user_provider"),
    )
    op.create_index(op.f("ix_auth_providers_user_id"), "auth_providers", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_auth_providers_user_id"), table_name="auth_providers")
    op.drop_table("auth_providers")
    op.drop_index("uq_users_email_lower", table_name="users")
    op.drop_column("users", "token_version")
