from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.schemas.common import validate_rag
from app.schemas.deliverable import DeliverableOut


class JiraInitiative(BaseModel):
    key: str = Field(max_length=30)
    url: str = Field(max_length=500)


class ProjectBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None
    jira_initiatives: list[JiraInitiative] = []
    pm_name: Optional[str] = Field(default=None, max_length=120)
    pm_employee_id: Optional[str] = Field(default=None, max_length=20)
    tpm_name: Optional[str] = Field(default=None, max_length=120)
    tpm_employee_id: Optional[str] = Field(default=None, max_length=20)
    tech_lead_name: Optional[str] = Field(default=None, max_length=120)
    tech_lead_employee_id: Optional[str] = Field(default=None, max_length=20)
    testing_lead_name: Optional[str] = Field(default=None, max_length=120)
    testing_lead_employee_id: Optional[str] = Field(default=None, max_length=20)
    start_date: Optional[date] = None
    go_live_date: Optional[date] = None


class ProjectCreate(ProjectBase):
    rag_status: str

    @field_validator("rag_status")
    @classmethod
    def _rag(cls, v: str) -> str:
        return validate_rag(v)

    @model_validator(mode="after")
    def _dates(self) -> "ProjectCreate":
        if self.start_date and self.go_live_date and self.go_live_date < self.start_date:
            raise ValueError("go_live_date cannot be before start_date")
        return self


class ProjectUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    jira_initiatives: Optional[list[JiraInitiative]] = None
    pm_name: Optional[str] = Field(default=None, max_length=120)
    pm_employee_id: Optional[str] = Field(default=None, max_length=20)
    tpm_name: Optional[str] = Field(default=None, max_length=120)
    tpm_employee_id: Optional[str] = Field(default=None, max_length=20)
    tech_lead_name: Optional[str] = Field(default=None, max_length=120)
    tech_lead_employee_id: Optional[str] = Field(default=None, max_length=20)
    testing_lead_name: Optional[str] = Field(default=None, max_length=120)
    testing_lead_employee_id: Optional[str] = Field(default=None, max_length=20)
    start_date: Optional[date] = None
    go_live_date: Optional[date] = None
    rag_status: Optional[str] = None

    @field_validator("rag_status")
    @classmethod
    def _rag(cls, v: Optional[str]) -> Optional[str]:
        return validate_rag(v) if v is not None else v


class ProjectSummary(BaseModel):
    """Lightweight row for the landing list."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    rag_status: str
    start_date: Optional[date] = None
    go_live_date: Optional[date] = None
    created_at: datetime


class ProjectOut(ProjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rag_status: str
    created_at: datetime
    updated_at: datetime
    deliverables: list[DeliverableOut] = []
