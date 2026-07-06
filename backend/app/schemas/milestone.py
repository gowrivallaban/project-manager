from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.common import validate_milestone_status


class MilestoneBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    start_date: Optional[date] = None
    due_date: date
    status: str
    sort_order: int = 0

    @field_validator("status")
    @classmethod
    def _status(cls, v: str) -> str:
        return validate_milestone_status(v)

    @model_validator(mode="after")
    def _dates(self) -> "MilestoneBase":
        if self.start_date and self.due_date < self.start_date:
            raise ValueError("due_date cannot be before start_date")
        return self


class MilestoneCreate(MilestoneBase):
    pass


class MilestoneUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    start_date: Optional[date] = None
    due_date: Optional[date] = None
    status: Optional[str] = None
    sort_order: Optional[int] = None

    @field_validator("status")
    @classmethod
    def _status(cls, v: Optional[str]) -> Optional[str]:
        return validate_milestone_status(v) if v is not None else v


class MilestoneOut(MilestoneBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
