from datetime import datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import PKMixin, TimestampMixin


class SolutionIntent(PKMixin, TimestampMixin, Base):
    """One versioned solution intent per impacted application: architecture
    diagrams (C1-C4 attachments) plus API/Kafka spec links and event names."""

    __tablename__ = "solution_intents"

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    impacted_application_id: Mapped[int] = mapped_column(
        BigInteger,
        ForeignKey("impacted_applications.id", ondelete="CASCADE"),
        nullable=False,
    )
    version: Mapped[str] = mapped_column(String(20), nullable=False, default="1.0")

    # Variable-length lists edited as a unit; never joined against → JSONB.
    api_spec_links: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)   # [{label,url}]
    kafka_spec_links: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)  # [{label,url}]
    api_names: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)         # [str]
    kafka_event_names: Mapped[list] = mapped_column(JSONB, nullable=False, default=list) # [str]
    notes: Mapped[Optional[str]] = mapped_column(Text)

    attachments: Mapped[list["Attachment"]] = relationship(
        back_populates="solution_intent", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        UniqueConstraint(
            "impacted_application_id", "version", name="uq_solution_intent_app_version"
        ),
        Index("ix_solution_intents_project_id", "project_id"),
    )


class Attachment(PKMixin, Base):
    __tablename__ = "attachments"

    solution_intent_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("solution_intents.id", ondelete="CASCADE"), nullable=False
    )
    diagram_level: Mapped[str] = mapped_column(String(10), nullable=False)  # YAML C1-C4
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    content_type: Mapped[Optional[str]] = mapped_column(String(100))
    size_bytes: Mapped[Optional[int]] = mapped_column(BigInteger)
    storage_key: Mapped[str] = mapped_column(String(500), unique=True, nullable=False)
    uploaded_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    solution_intent: Mapped["SolutionIntent"] = relationship(back_populates="attachments")

    __table_args__ = (Index("ix_attachments_solution_intent_id", "solution_intent_id"),)
