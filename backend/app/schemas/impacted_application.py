from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class ImpactedApplicationBase(BaseModel):
    product_name: str = Field(min_length=1, max_length=200)
    seal_id: str = Field(min_length=1, max_length=30)
    product_owner_name: Optional[str] = Field(default=None, max_length=120)
    product_owner_employee_id: Optional[str] = Field(default=None, max_length=20)
    tech_lead_name: Optional[str] = Field(default=None, max_length=120)
    tech_lead_employee_id: Optional[str] = Field(default=None, max_length=20)
    architect_lead_name: Optional[str] = Field(default=None, max_length=120)
    architect_lead_employee_id: Optional[str] = Field(default=None, max_length=20)
    notes: Optional[str] = None


class ImpactedApplicationCreate(ImpactedApplicationBase):
    pass


class ImpactedApplicationUpdate(BaseModel):
    product_name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    seal_id: Optional[str] = Field(default=None, min_length=1, max_length=30)
    product_owner_name: Optional[str] = Field(default=None, max_length=120)
    product_owner_employee_id: Optional[str] = Field(default=None, max_length=20)
    tech_lead_name: Optional[str] = Field(default=None, max_length=120)
    tech_lead_employee_id: Optional[str] = Field(default=None, max_length=20)
    architect_lead_name: Optional[str] = Field(default=None, max_length=120)
    architect_lead_employee_id: Optional[str] = Field(default=None, max_length=20)
    notes: Optional[str] = None


class ImpactedApplicationOut(ImpactedApplicationBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
