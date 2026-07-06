from datetime import date
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.common import validate_risk_kind, validate_risk_severity, validate_risk_status


class RiskAppRef(BaseModel):
    """Slim reference to an impacted application, embedded in a risk."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    product_name: str
    seal_id: str


class RiskBase(BaseModel):
    kind: str
    title: str = Field(min_length=1, max_length=200)
    details: Optional[str] = None
    due_date: Optional[date] = None
    assigned_to_name: Optional[str] = Field(default=None, max_length=120)
    assigned_to_employee_id: Optional[str] = Field(default=None, max_length=20)
    status: str
    severity: Optional[str] = None

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: str) -> str:
        return validate_risk_kind(v)

    @field_validator("status")
    @classmethod
    def _status(cls, v: str) -> str:
        return validate_risk_status(v)

    @field_validator("severity")
    @classmethod
    def _severity(cls, v: Optional[str]) -> Optional[str]:
        return validate_risk_severity(v) if v is not None else v


class RiskCreate(RiskBase):
    impacted_application_ids: list[int] = []


class RiskUpdate(BaseModel):
    kind: Optional[str] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    details: Optional[str] = None
    due_date: Optional[date] = None
    assigned_to_name: Optional[str] = Field(default=None, max_length=120)
    assigned_to_employee_id: Optional[str] = Field(default=None, max_length=20)
    status: Optional[str] = None
    severity: Optional[str] = None
    impacted_application_ids: Optional[list[int]] = None

    @field_validator("kind")
    @classmethod
    def _kind(cls, v: Optional[str]) -> Optional[str]:
        return validate_risk_kind(v) if v is not None else v

    @field_validator("status")
    @classmethod
    def _status(cls, v: Optional[str]) -> Optional[str]:
        return validate_risk_status(v) if v is not None else v

    @field_validator("severity")
    @classmethod
    def _severity(cls, v: Optional[str]) -> Optional[str]:
        return validate_risk_severity(v) if v is not None else v


class RiskOut(RiskBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    impacted_applications: list[RiskAppRef] = []
