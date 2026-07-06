from fastapi import APIRouter

from app.core.config import frontend_config, get_config
from app.core.deps import CurrentUser

router = APIRouter(tags=["config"])


@router.get("/config")
def get_frontend_config(_: CurrentUser) -> dict:
    """Sanitized, whitelisted subset of the YAML config for the browser."""
    return frontend_config(get_config())
