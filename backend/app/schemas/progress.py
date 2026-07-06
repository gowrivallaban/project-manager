from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel


class ProgressItem(BaseModel):
    deliverable_id: int
    title: str
    kind: str
    jira_key: Optional[str] = None
    percent: int
    done_count: Optional[int] = None
    total_count: Optional[int] = None
    source: Literal["manual", "jira"]


class ProjectProgress(BaseModel):
    percent: int
    source: Literal["manual", "jira", "mixed"]
    fetched_at: datetime
    items: list[ProgressItem]
