from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class StatusUpdateCreate(BaseModel):
    note: str = Field(min_length=1)
    # rag_status is optional; if omitted the service snapshots the project's current RAG.


class StatusUpdateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    author_id: Optional[int] = None
    author_name: Optional[str] = None
    note: str
    rag_status: Optional[str] = None
    created_at: datetime


class RagHistoryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    old_status: Optional[str] = None
    new_status: str
    changed_by_username: Optional[str] = None
    changed_at: datetime
