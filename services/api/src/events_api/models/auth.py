from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from events_api.db.session import Base


class AuthProvider(Base):
    """Links a user account to an external identity provider subject."""

    __tablename__ = "auth_providers"
    __table_args__ = (
        UniqueConstraint("provider", "subject", name="uq_auth_providers_provider_subject"),
        UniqueConstraint("user_id", "provider", name="uq_auth_providers_user_provider"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    provider: Mapped[str] = mapped_column(String(32), nullable=False)
    subject: Mapped[str] = mapped_column(String(255), nullable=False)
    created_at: Mapped[datetime] = mapped_column(server_default=func.now(), nullable=False)
