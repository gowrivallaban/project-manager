"""First-admin bootstrap: if the users table is empty, create the initial
admin from FIRST_ADMIN_USERNAME / FIRST_ADMIN_PASSWORD env vars."""

import logging
import os

from sqlalchemy import func, select

from app.core.database import get_session_factory
from app.core.security import hash_password
from app.models.user import User

logger = logging.getLogger("portal.bootstrap")


def bootstrap_first_admin() -> None:
    db = get_session_factory()()
    try:
        count = db.scalar(select(func.count()).select_from(User)) or 0
        if count > 0:
            return
        username = os.environ.get("FIRST_ADMIN_USERNAME", "admin")
        password = os.environ.get("FIRST_ADMIN_PASSWORD", "change-me-now")
        db.add(
            User(
                username=username,
                email=f"{username}@localhost",
                full_name="Portal Administrator",
                role="admin",
                hashed_password=hash_password(password),
            )
        )
        db.commit()
        logger.warning(
            "Bootstrapped first admin user '%s'. CHANGE THIS PASSWORD — "
            "it came from the FIRST_ADMIN_PASSWORD environment variable.",
            username,
        )
    finally:
        db.close()
