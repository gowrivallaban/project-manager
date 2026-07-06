"""Thin Jira Cloud REST client (httpx, sync). Basic auth with email + API
token from the env var named in YAML."""

from __future__ import annotations

import logging

import httpx

from app.core.config import JiraConfig

logger = logging.getLogger("portal.jira")


class JiraClient:
    def __init__(self, cfg: JiraConfig) -> None:
        self.cfg = cfg
        self.base_url = cfg.base_url.rstrip("/")
        self._auth = (cfg.email, cfg.api_token())

    def search_issues(self, jql: str, fields: list[str]) -> list[dict]:
        """Paginate /rest/api/3/search and return raw issue dicts."""
        issues: list[dict] = []
        start_at = 0
        page_size = 100
        with httpx.Client(timeout=self.cfg.request_timeout_seconds) as client:
            while True:
                resp = client.get(
                    f"{self.base_url}/rest/api/3/search",
                    params={
                        "jql": jql,
                        "startAt": start_at,
                        "maxResults": page_size,
                        "fields": ",".join(fields),
                    },
                    auth=self._auth,
                )
                resp.raise_for_status()
                data = resp.json()
                batch = data.get("issues", [])
                issues.extend(batch)
                total = data.get("total", 0)
                start_at += len(batch)
                if not batch or start_at >= total:
                    break
        return issues
