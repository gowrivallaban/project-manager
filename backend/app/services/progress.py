"""Hybrid work-completion tracker.

Per deliverable/epic:
  - a manual percent_complete override wins if set;
  - else if jira.enabled and the row has a jira_key, pull live from Jira;
  - else map the YAML epic status → percent.

Any Jira failure logs a warning and falls back to manual for that row, so the
landing page never breaks when Jira is down. Results are cached per project.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from cachetools import TTLCache
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_config
from app.models.project import Deliverable
from app.schemas.progress import ProgressItem, ProjectProgress
from app.services.jira.provider import JiraProgressProvider

logger = logging.getLogger("portal.progress")

# Module-singleton cache; correct for a single-container deployment.
_cache: TTLCache = TTLCache(maxsize=256, ttl=get_config().jira.cache_ttl_seconds)


def invalidate_project(project_id: int) -> None:
    _cache.pop(project_id, None)


def _manual_percent(cfg, d: Deliverable) -> int:
    if d.percent_complete is not None:
        return d.percent_complete
    return cfg.epic_status_percent(d.status)


def compute_progress(db: Session, project_id: int) -> ProjectProgress:
    cached = _cache.get(project_id)
    if cached is not None:
        return cached

    cfg = get_config()
    deliverables = db.scalars(
        select(Deliverable)
        .where(Deliverable.project_id == project_id)
        .order_by(Deliverable.sort_order, Deliverable.id)
    ).all()

    jira_provider = (
        JiraProgressProvider(cfg.jira)
        if cfg.jira.enabled and cfg.jira.api_token()
        else None
    )

    items: list[ProgressItem] = []
    used_jira = False
    used_manual = False

    for d in deliverables:
        percent: int
        source = "manual"
        done_count = total_count = None

        if d.percent_complete is None and jira_provider and d.jira_key:
            try:
                percent, done_count, total_count = jira_provider.epic_percent(d.jira_key)
                source = "jira"
                used_jira = True
            except Exception as exc:  # degrade gracefully
                logger.warning(
                    "Jira progress failed for %s (%s); using manual", d.jira_key, exc
                )
                percent = _manual_percent(cfg, d)
                used_manual = True
        else:
            percent = _manual_percent(cfg, d)
            used_manual = True

        items.append(
            ProgressItem(
                deliverable_id=d.id,
                title=d.title,
                kind=d.kind,
                jira_key=d.jira_key,
                percent=percent,
                done_count=done_count,
                total_count=total_count,
                source=source,  # type: ignore[arg-type]
            )
        )

    overall = round(sum(i.percent for i in items) / len(items)) if items else 0
    if used_jira and used_manual:
        overall_source = "mixed"
    elif used_jira:
        overall_source = "jira"
    else:
        overall_source = "manual"

    result = ProjectProgress(
        percent=overall,
        source=overall_source,  # type: ignore[arg-type]
        fetched_at=datetime.now(timezone.utc),
        items=items,
    )
    _cache[project_id] = result
    return result
