"""YAML-driven application configuration.

The active profile is selected by APP_ENV (local | dev) and loaded once at
startup from CONFIG_DIR/app-config.{APP_ENV}.yaml. Validation is strict and
fails fast so a bad YAML never boots. Secrets are never stored in YAML —
*_env fields name the environment variable that holds the secret.
"""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, Field, field_validator, model_validator

VALID_ENVS = ("local", "dev")


class AppMeta(BaseModel):
    name: str
    company_name: str
    env: Literal["local", "dev"]


class AuthConfig(BaseModel):
    token_expiry_hours: int = 12


class RagStatus(BaseModel):
    value: str
    label: str
    color: str


class DiagramLevel(BaseModel):
    value: str
    label: str


class EpicStatus(BaseModel):
    value: str
    label: str
    percent: int = Field(ge=0, le=100)


class Section(BaseModel):
    key: str
    label: str
    order: int
    enabled: bool = True


class SortOption(BaseModel):
    value: str
    label: str


class DefaultSort(BaseModel):
    value: str
    order: Literal["asc", "desc"] = "desc"


class LandingConfig(BaseModel):
    sort_options: list[SortOption]
    default_sort: DefaultSort

    @model_validator(mode="after")
    def default_sort_must_be_an_option(self) -> "LandingConfig":
        values = {o.value for o in self.sort_options}
        if self.default_sort.value not in values:
            raise ValueError(
                f"landing.default_sort.value {self.default_sort.value!r} "
                f"is not one of landing.sort_options {sorted(values)}"
            )
        return self


class LocalStorage(BaseModel):
    base_path: str


class S3Storage(BaseModel):
    bucket: str
    region: str


class StorageConfig(BaseModel):
    mode: Literal["local", "s3"]
    local: LocalStorage
    s3: S3Storage
    file_type_prefixes: dict[str, str]
    max_upload_mb: int = 25
    allowed_extensions: list[str]

    @field_validator("file_type_prefixes")
    @classmethod
    def must_have_default_prefix(cls, v: dict[str, str]) -> dict[str, str]:
        if "default" not in v:
            raise ValueError("storage.file_type_prefixes must contain a 'default' entry")
        return v


class JiraConfig(BaseModel):
    enabled: bool = False
    base_url: str = ""
    email: str = ""
    api_token_env: str = "JIRA_API_TOKEN"
    browse_url_template: str = "{base_url}/browse/{key}"
    completion_method: Literal["status_category", "story_points"] = "status_category"
    story_points_field: str = "customfield_10016"
    epic_jql_template: str = 'parent = "{epic_key}"'
    cache_ttl_seconds: int = 300
    request_timeout_seconds: int = 10

    def api_token(self) -> str:
        return os.environ.get(self.api_token_env, "")

    def browse_url(self, key: str) -> str:
        return self.browse_url_template.format(base_url=self.base_url.rstrip("/"), key=key)


class AIProviderConfig(BaseModel):
    model: str
    api_key_env: str


class AIConfig(BaseModel):
    enabled: bool = True
    provider: str = "anthropic"
    providers: dict[str, AIProviderConfig]
    max_tokens: int = 8192
    write_actions_enabled: bool = True
    system_prompt: str
    suggestions: list[str] = []

    @model_validator(mode="after")
    def provider_must_be_configured(self) -> "AIConfig":
        if self.provider not in self.providers:
            raise ValueError(
                f"ai.provider {self.provider!r} has no entry under ai.providers "
                f"(configured: {sorted(self.providers)})"
            )
        return self

    @property
    def active(self) -> AIProviderConfig:
        return self.providers[self.provider]

    def api_key(self) -> str:
        return os.environ.get(self.active.api_key_env, "")

    def runtime_enabled(self) -> bool:
        """AI is usable only when enabled in YAML AND the active key env is set."""
        return self.enabled and bool(self.api_key())


class EmailTemplate(BaseModel):
    subject: str
    body: str


class EmailConfig(BaseModel):
    address_pattern: str
    templates: dict[str, EmailTemplate]

    @field_validator("templates")
    @classmethod
    def must_have_default_template(cls, v: dict[str, EmailTemplate]) -> dict[str, EmailTemplate]:
        if "default" not in v:
            raise ValueError("email.templates must contain a 'default' entry")
        return v


class ExportsConfig(BaseModel):
    formats: list[Literal["pdf", "excel"]]
    pdf_footer: str = ""
    logo_path: Optional[str] = None


class AppConfig(BaseModel):
    app: AppMeta
    auth: AuthConfig
    rag_statuses: list[RagStatus]
    meeting_frequencies: list[str]
    diagram_levels: list[DiagramLevel]
    epic_statuses: list[EpicStatus]
    action_item_statuses: list[str]
    risk_kinds: list[str]
    risk_statuses: list[str]
    risk_severities: list[str]
    milestone_statuses: list[str]
    sections: list[Section]
    landing: LandingConfig
    storage: StorageConfig
    jira: JiraConfig
    ai: AIConfig
    email: EmailConfig
    exports: ExportsConfig

    @model_validator(mode="after")
    def section_keys_unique(self) -> "AppConfig":
        keys = [s.key for s in self.sections]
        if len(keys) != len(set(keys)):
            raise ValueError(f"sections keys must be unique, got {keys}")
        return self

    # ── convenience lookups used by validators/services ──────────────────────
    def rag_values(self) -> list[str]:
        return [s.value for s in self.rag_statuses]

    def epic_status_values(self) -> list[str]:
        return [s.value for s in self.epic_statuses]

    def epic_status_percent(self, value: str) -> int:
        for s in self.epic_statuses:
            if s.value == value:
                return s.percent
        return 0

    def diagram_level_values(self) -> list[str]:
        return [d.value for d in self.diagram_levels]


def _config_dir() -> Path:
    explicit = os.environ.get("CONFIG_DIR")
    if explicit:
        return Path(explicit)
    container_default = Path("/config")
    if container_default.is_dir():
        return container_default
    # Running outside a container (e.g. tooling): repo-root /config
    return Path(__file__).resolve().parents[3] / "config"


def config_path() -> Path:
    env = os.environ.get("APP_ENV", "local")
    if env not in VALID_ENVS:
        raise RuntimeError(f"APP_ENV must be one of {VALID_ENVS}, got {env!r}")
    return _config_dir() / f"app-config.{env}.yaml"


@lru_cache(maxsize=1)
def get_config() -> AppConfig:
    path = config_path()
    if not path.is_file():
        raise RuntimeError(f"Config file not found: {path}")
    data = yaml.safe_load(path.read_text())
    return AppConfig.model_validate(data)


def reset_config_cache() -> None:
    """Test helper — forces the next get_config() to re-read the YAML."""
    get_config.cache_clear()


def frontend_config(cfg: AppConfig) -> dict:
    """The sanitized subset served to the browser via GET /api/config.

    Whitelist only: never expose env-var names, bucket names, paths, base
    URLs of internal services, or provider/model identifiers.
    """
    return {
        "app": {"name": cfg.app.name, "company_name": cfg.app.company_name, "env": cfg.app.env},
        "rag_statuses": [s.model_dump() for s in cfg.rag_statuses],
        "meeting_frequencies": cfg.meeting_frequencies,
        "diagram_levels": [d.model_dump() for d in cfg.diagram_levels],
        "epic_statuses": [s.model_dump() for s in cfg.epic_statuses],
        "action_item_statuses": cfg.action_item_statuses,
        "risk_kinds": cfg.risk_kinds,
        "risk_statuses": cfg.risk_statuses,
        "risk_severities": cfg.risk_severities,
        "milestone_statuses": cfg.milestone_statuses,
        "sections": [s.model_dump() for s in sorted(cfg.sections, key=lambda s: s.order) if s.enabled],
        "landing": {
            "sort_options": [o.model_dump() for o in cfg.landing.sort_options],
            "default_sort": cfg.landing.default_sort.model_dump(),
        },
        "uploads": {
            "max_upload_mb": cfg.storage.max_upload_mb,
            "allowed_extensions": cfg.storage.allowed_extensions,
        },
        "jira": {
            "enabled": cfg.jira.enabled,
            "browse_url_template": cfg.jira.browse_url_template.format(
                base_url=cfg.jira.base_url.rstrip("/"), key="{key}"
            ),
        },
        "ai": {
            "enabled": cfg.ai.runtime_enabled(),
            "write_actions_enabled": cfg.ai.write_actions_enabled,
            "suggestions": cfg.ai.suggestions,
        },
        "email": {
            "address_pattern": cfg.email.address_pattern,
            "templates": {k: t.model_dump() for k, t in cfg.email.templates.items()},
        },
        "exports": {"formats": cfg.exports.formats},
    }
