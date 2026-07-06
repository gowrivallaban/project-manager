from typing import Optional

from sqlalchemy import BigInteger, ForeignKey, Index, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.models.base import PKMixin, TimestampMixin


class ImpactedApplication(PKMixin, TimestampMixin, Base):
    __tablename__ = "impacted_applications"

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    product_name: Mapped[str] = mapped_column(String(200), nullable=False)
    seal_id: Mapped[str] = mapped_column(String(30), nullable=False)
    product_owner_name: Mapped[Optional[str]] = mapped_column(String(120))
    product_owner_employee_id: Mapped[Optional[str]] = mapped_column(String(20))
    tech_lead_name: Mapped[Optional[str]] = mapped_column(String(120))
    tech_lead_employee_id: Mapped[Optional[str]] = mapped_column(String(20))
    architect_lead_name: Mapped[Optional[str]] = mapped_column(String(120))
    architect_lead_employee_id: Mapped[Optional[str]] = mapped_column(String(20))
    notes: Mapped[Optional[str]] = mapped_column(Text)

    __table_args__ = (
        UniqueConstraint("project_id", "seal_id", name="uq_impacted_app_project_seal"),
        Index("ix_impacted_applications_project_id", "project_id"),
    )
