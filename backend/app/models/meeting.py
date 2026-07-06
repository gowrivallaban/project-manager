from datetime import date, time
from typing import Optional

from sqlalchemy import BigInteger, Date, ForeignKey, Index, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.base import PKMixin, TimestampMixin


class Meeting(PKMixin, TimestampMixin, Base):
    __tablename__ = "meetings"

    project_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)  # short description
    notes: Mapped[Optional[str]] = mapped_column(Text)
    frequency: Mapped[str] = mapped_column(String(30), nullable=False)  # YAML
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    meeting_link: Mapped[Optional[str]] = mapped_column(String(500))

    action_items: Mapped[list["MeetingActionItem"]] = relationship(
        back_populates="meeting", cascade="all, delete-orphan", passive_deletes=True
    )

    __table_args__ = (Index("ix_meetings_project_id", "project_id"),)


class MeetingActionItem(PKMixin, TimestampMixin, Base):
    __tablename__ = "meeting_action_items"

    meeting_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("meetings.id", ondelete="CASCADE"), nullable=False
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    owner_name: Mapped[Optional[str]] = mapped_column(String(120))
    owner_employee_id: Mapped[Optional[str]] = mapped_column(String(20))
    due_date: Mapped[Optional[date]] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(30), nullable=False)  # YAML action_item_statuses

    meeting: Mapped["Meeting"] = relationship(back_populates="action_items")

    __table_args__ = (Index("ix_meeting_action_items_meeting_id", "meeting_id"),)
