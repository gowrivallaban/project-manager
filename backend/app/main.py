import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.router import api_router, root_router
from app.bootstrap import bootstrap_first_admin
from app.core.config import get_config

logger = logging.getLogger("portal")
logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    cfg = get_config()  # fail fast on invalid YAML
    logger.info(
        "Config loaded: env=%s storage=%s jira=%s ai=%s(provider=%s)",
        cfg.app.env,
        cfg.storage.mode,
        "live" if cfg.jira.enabled else "manual",
        "on" if cfg.ai.runtime_enabled() else "off",
        cfg.ai.provider,
    )
    bootstrap_first_admin()
    yield


def create_app() -> FastAPI:
    cfg = get_config()
    app = FastAPI(title=cfg.app.name, lifespan=lifespan)
    app.include_router(root_router)
    app.include_router(api_router)
    return app


app = create_app()
