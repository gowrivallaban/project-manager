from datetime import date
from typing import Optional

from sqlalchemy import BigInteger, Date, ForeignKey, Index, String, Table, Column, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import PKMixin, TimestampMixin

# M2M join: a risk/blocker can impact several applications (requirement 12).
risk_impacted_applications = Table(
    "risk_impacted_applications",
    Base.metadata,
    Column(
        "risk_id",
        BigInteger,
        ForeignKey("risks_blockers.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "impacted_application_id",
        BigInteger,
        ForeignKey("impacted_applications.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class RiskBlocker(PKMixin, TimestampMixin, Base):
    __tablename__ = "risks_blockers"

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False)  # YAML risk_kinds
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    details: Mapped[Optional[str]] = mapped_column(Text)
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    assigned_to_name: Mapped[Optional[str]] = mapped_column(String(120))
    assigned_to_employee_id: Mapped[Optional[str]] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # YAML risk_statuses
    severity: Mapped[Optional[str]] = mapped_column(String(20))  # YAML risk_severities

    impacted_applications = relationship(
        "ImpactedApplication",
        secondary=risk_impacted_applications,
        lazy="selectin",
    )

    __table_args__ = (Index("ix_risks_blockers_project_id", "project_id"),)
