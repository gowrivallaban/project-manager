from typing import Optional

from sqlalchemy import BigInteger, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import PKMixin, TimestampMixin


class StatusUpdate(PKMixin, TimestampMixin, Base):
    """Dated PM status notes. RAG-change history lives in project.RagHistory."""

    __tablename__ = "status_updates"

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    author_id: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    author_name: Mapped[Optional[str]] = mapped_column(String(120))  # denormalized snapshot
    note: Mapped[str] = mapped_column(Text, nullable=False)
    rag_status: Mapped[Optional[str]] = mapped_column(String(30))  # RAG at time of note

    __table_args__ = (Index("ix_status_updates_project_id", "project_id"),)
