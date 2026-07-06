from datetime import date, datetime
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import PKMixin, TimestampMixin


class Project(PKMixin, TimestampMixin, Base):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)

    # Display-only list of {"key","url"} — never queried individually, so JSONB.
    jira_initiatives: Mapped[list] = mapped_column(JSONB, nullable=False, default=list)

    # Contact pairs (name + employee id) for the four standard roles.
    pm_name: Mapped[Optional[str]] = mapped_column(String(120))
    pm_employee_id: Mapped[Optional[str]] = mapped_column(String(20))
    tpm_name: Mapped[Optional[str]] = mapped_column(String(120))
    tpm_employee_id: Mapped[Optional[str]] = mapped_column(String(20))
    tech_lead_name: Mapped[Optional[str]] = mapped_column(String(120))
    tech_lead_employee_id: Mapped[Optional[str]] = mapped_column(String(20))
    testing_lead_name: Mapped[Optional[str]] = mapped_column(String(120))
    testing_lead_employee_id: Mapped[Optional[str]] = mapped_column(String(20))

    start_date: Mapped[Optional[date]] = mapped_column(Date)
    go_live_date: Mapped[Optional[date]] = mapped_column(Date)

    # YAML-driven value; validated against config in the Pydantic schema.
    rag_status: Mapped[str] = mapped_column(String(30), nullable=False)

    created_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    updated_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )

    deliverables: Mapped[list["Deliverable"]] = relationship(
        back_populates="project", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (
        Index("ix_projects_created_at", "created_at"),
        Index("ix_projects_go_live_date", "go_live_date"),
        Index("ix_projects_rag_status", "rag_status"),
        Index("ix_projects_name", "name"),
    )


class Deliverable(PKMixin, TimestampMixin, Base):
    """Covers both deliverables and epics (kind). A jira_key enables live Jira
    progress for the row; otherwise progress comes from status/percent."""

    __tablename__ = "deliverables"

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # deliverable | epic
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    jira_key: Mapped[Optional[str]] = mapped_column(String(30))
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # YAML epic_statuses
    percent_complete: Mapped[Optional[int]] = mapped_column(SmallInteger)  # manual override
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    project: Mapped["Project"] = relationship(back_populates="deliverables")

    __table_args__ = (Index("ix_deliverables_project_id", "project_id"),)


class RagHistory(PKMixin, Base):
    """Automatic RAG-change history; written by the project-update service when
    rag_status changes. Feeds the trend chart in Executive Updates."""

    __tablename__ = "rag_history"

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    old_status: Mapped[Optional[str]] = mapped_column(String(30))  # NULL on create
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_by: Mapped[Optional[int]] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="SET NULL")
    )
    changed_by_username: Mapped[Optional[str]] = mapped_column(String(50))
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (Index("ix_rag_history_project_changed", "project_id", "changed_at"),)
