from typing import Optional

from sqlalchemy import BigInteger, ForeignKey, Index, String, Boolean
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import PKMixin, TimestampMixin


class AuditLog(PKMixin, TimestampMixin, Base):
    __tablename__ = "audit_log"

    # Nullable so user-management events (project_id NULL) survive and audit rows
    # outlive the projects they describe.
    project_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="SET NULL"), nullable=True
    )
    entity_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[Optional[int]] = mapped_column(BigInteger, nullable=True)
    entity_label: Mapped[Optional[str]] = mapped_column(String(200))
    action: Mapped[str] = mapped_column(String(10), nullable=False)  # create|update|delete
    changes: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    actor_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    actor_username: Mapped[Optional[str]] = mapped_column(String(50))
    via_ai: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")

    __table_args__ = (Index("ix_audit_log_project_created", "project_id", "created_at"),)
