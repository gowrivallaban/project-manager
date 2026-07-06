"""The browser config must never leak secrets, env-var names, buckets, paths,
base URLs, or provider/model identifiers — for BOTH profiles."""

import json

import pytest
import yaml

from app.core.config import AppConfig, _config_dir, frontend_config

# Substrings that would betray a leaked secret/internal identifier.
_FORBIDDEN = [
    "api_key_env",
    "api_token_env",
    "ANTHROPIC_API_KEY",
    "OPENAI_API_KEY",
    "GEMINI_API_KEY",
    "JIRA_API_TOKEN",
    "claude-opus",
    "gpt-5",
    "gemini-",
    "base_path",
    "/data/uploads",
    "bucket",
    "providers",
    "system_prompt",
]


def _load_profile(env: str) -> AppConfig:
    path = _config_dir() / f"app-config.{env}.yaml"
    return AppConfig.model_validate(yaml.safe_load(path.read_text()))


@pytest.mark.parametrize("env", ["local", "dev"])
def test_frontend_config_has_no_secrets(env):
    cfg = _load_profile(env)
    blob = json.dumps(frontend_config(cfg)).lower()
    for needle in _FORBIDDEN:
        assert needle.lower() not in blob, f"{needle!r} leaked into frontend config ({env})"


@pytest.mark.parametrize("env", ["local", "dev"])
def test_frontend_config_ai_exposes_only_safe_keys(env):
    cfg = _load_profile(env)
    ai = frontend_config(cfg)["ai"]
    assert set(ai) == {"enabled", "write_actions_enabled", "suggestions"}
