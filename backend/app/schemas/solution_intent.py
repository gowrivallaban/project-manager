from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class SpecLink(BaseModel):
    label: str = Field(max_length=200)
    url: str = Field(max_length=500)


class AttachmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    solution_intent_id: int
    diagram_level: str
    original_filename: str
    content_type: Optional[str] = None
    size_bytes: Optional[int] = None
    uploaded_at: datetime


class SolutionIntentBase(BaseModel):
    impacted_application_id: int
    version: str = Field(default="1.0", max_length=20)
    api_spec_links: list[SpecLink] = []
    kafka_spec_links: list[SpecLink] = []
    api_names: list[str] = []
    kafka_event_names: list[str] = []
    notes: Optional[str] = None


class SolutionIntentCreate(SolutionIntentBase):
    pass


class SolutionIntentUpdate(BaseModel):
    version: Optional[str] = Field(default=None, max_length=20)
    api_spec_links: Optional[list[SpecLink]] = None
    kafka_spec_links: Optional[list[SpecLink]] = None
    api_names: Optional[list[str]] = None
    kafka_event_names: Optional[list[str]] = None
    notes: Optional[str] = None


class SolutionIntentOut(SolutionIntentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    attachments: list[AttachmentOut] = []
