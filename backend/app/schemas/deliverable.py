from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import validate_epic_status


class DeliverableBase(BaseModel):
    kind: Literal["deliverable", "epic"] = "deliverable"
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    jira_key: Optional[str] = Field(default=None, max_length=30)
    status: str
    percent_complete: Optional[int] = Field(default=None, ge=0, le=100)
    sort_order: int = 0

    @field_validator("status")
    @classmethod
    def _status(cls, v: str) -> str:
        return validate_epic_status(v)


class DeliverableCreate(DeliverableBase):
    pass


class DeliverableUpdate(BaseModel):
    kind: Optional[Literal["deliverable", "epic"]] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    jira_key: Optional[str] = Field(default=None, max_length=30)
    status: Optional[str] = None
    percent_complete: Optional[int] = Field(default=None, ge=0, le=100)
    sort_order: Optional[int] = None

    @field_validator("status")
    @classmethod
    def _status(cls, v: Optional[str]) -> Optional[str]:
        return validate_epic_status(v) if v is not None else v


class DeliverableOut(DeliverableBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
