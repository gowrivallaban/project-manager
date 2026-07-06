"""Shared validators that check a value against the loaded YAML config."""

from __future__ import annotations

from app.core.config import get_config


def validate_choice(value: str, allowed: list[str], field: str) -> str:
    if value not in allowed:
        raise ValueError(f"{field} must be one of {allowed}, got {value!r}")
    return value


def validate_rag(value: str) -> str:
    return validate_choice(value, get_config().rag_values(), "rag_status")


def validate_epic_status(value: str) -> str:
    return validate_choice(value, get_config().epic_status_values(), "status")


def validate_frequency(value: str) -> str:
    return validate_choice(value, get_config().meeting_frequencies, "frequency")


def validate_diagram_level(value: str) -> str:
    return validate_choice(value, get_config().diagram_level_values(), "diagram_level")


def validate_action_item_status(value: str) -> str:
    return validate_choice(value, get_config().action_item_statuses, "status")


def validate_risk_kind(value: str) -> str:
    return validate_choice(value, get_config().risk_kinds, "kind")


def validate_risk_status(value: str) -> str:
    return validate_choice(value, get_config().risk_statuses, "status")


def validate_risk_severity(value: str) -> str:
    return validate_choice(value, get_config().risk_severities, "severity")


def validate_milestone_status(value: str) -> str:
    return validate_choice(value, get_config().milestone_statuses, "status")
