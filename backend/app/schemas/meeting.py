from datetime import date, time
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from app.schemas.common import validate_action_item_status, validate_frequency


# ── Action items ─────────────────────────────────────────────────────────────
class ActionItemBase(BaseModel):
    description: str = Field(min_length=1)
    owner_name: Optional[str] = Field(default=None, max_length=120)
    owner_employee_id: Optional[str] = Field(default=None, max_length=20)
    due_date: Optional[date] = None
    status: str

    @field_validator("status")
    @classmethod
    def _status(cls, v: str) -> str:
        return validate_action_item_status(v)


class ActionItemCreate(ActionItemBase):
    pass


class ActionItemUpdate(BaseModel):
    description: Optional[str] = Field(default=None, min_length=1)
    owner_name: Optional[str] = Field(default=None, max_length=120)
    owner_employee_id: Optional[str] = Field(default=None, max_length=20)
    due_date: Optional[date] = None
    status: Optional[str] = None

    @field_validator("status")
    @classmethod
    def _status(cls, v: Optional[str]) -> Optional[str]:
        return validate_action_item_status(v) if v is not None else v


class ActionItemOut(ActionItemBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    meeting_id: int


class OverdueActionItemOut(ActionItemOut):
    """Cross-meeting rollup entry — carries the parent meeting title."""

    meeting_title: str


# ── Meetings ─────────────────────────────────────────────────────────────────
class MeetingBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    notes: Optional[str] = None
    frequency: str
    start_time: time
    end_time: time
    meeting_link: Optional[str] = Field(default=None, max_length=500)

    @field_validator("frequency")
    @classmethod
    def _freq(cls, v: str) -> str:
        return validate_frequency(v)

    @model_validator(mode="after")
    def _times(self) -> "MeetingBase":
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time")
        return self


class MeetingCreate(MeetingBase):
    pass


class MeetingUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    notes: Optional[str] = None
    frequency: Optional[str] = None
    start_time: Optional[time] = None
    end_time: Optional[time] = None
    meeting_link: Optional[str] = Field(default=None, max_length=500)

    @field_validator("frequency")
    @classmethod
    def _freq(cls, v: Optional[str]) -> Optional[str]:
        return validate_frequency(v) if v is not None else v


class MeetingOut(MeetingBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    action_items: list[ActionItemOut] = []

    @computed_field  # duration is derived, never stored (requirement 4)
    @property
    def duration_minutes(self) -> int:
        start = self.start_time.hour * 60 + self.start_time.minute
        end = self.end_time.hour * 60 + self.end_time.minute
        return end - start
