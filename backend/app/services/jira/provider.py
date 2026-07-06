"""Jira-backed progress for a single deliverable/epic that carries a jira_key."""

from __future__ import annotations

import logging

from app.core.config import JiraConfig
from app.services.jira.client import JiraClient

logger = logging.getLogger("portal.jira")


class JiraProgressProvider:
    def __init__(self, cfg: JiraConfig) -> None:
        self.cfg = cfg
        self.client = JiraClient(cfg)

    def epic_percent(self, epic_key: str) -> tuple[int, int, int]:
        """Return (percent, done_count, total_count) for an epic's children.

        Raises on any Jira error — the caller degrades to manual.
        """
        jql = self.cfg.epic_jql_template.format(epic_key=epic_key)

        if self.cfg.completion_method == "story_points":
            field = self.cfg.story_points_field
            issues = self.client.search_issues(jql, fields=["status", field])
            total_pts = 0.0
            done_pts = 0.0
            for issue in issues:
                f = issue.get("fields", {})
                pts = f.get(field) or 0
                total_pts += pts
                if (f.get("status", {}).get("statusCategory", {}).get("key")) == "done":
                    done_pts += pts
            if total_pts == 0:
                return (0, 0, len(issues))
            return (round(done_pts / total_pts * 100), int(done_pts), int(total_pts))

        # status_category method: fraction of child issues in a done category.
        issues = self.client.search_issues(jql, fields=["status"])
        total = len(issues)
        if total == 0:
            return (0, 0, 0)
        done = sum(
            1
            for i in issues
            if i.get("fields", {}).get("status", {}).get("statusCategory", {}).get("key")
            == "done"
        )
        return (round(done / total * 100), done, total)
