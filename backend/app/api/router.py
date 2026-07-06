from fastapi import APIRouter

from app.api.routes import (
    ai,
    attachments,
    audit,
    auth,
    config,
    deliverables,
    executive,
    exports,
    health,
    impacted_applications,
    meetings,
    milestones,
    progress,
    projects,
    risks,
    solution_intents,
    status_updates,
    users,
)

# Health endpoints live at the root (ALB targets), everything else under /api.
root_router = APIRouter()
root_router.include_router(health.router)

api_router = APIRouter(prefix="/api")
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(config.router)
api_router.include_router(projects.router)
api_router.include_router(deliverables.router)
api_router.include_router(impacted_applications.router)
api_router.include_router(meetings.router)
api_router.include_router(milestones.router)
api_router.include_router(risks.router)
api_router.include_router(status_updates.router)
api_router.include_router(solution_intents.router)
api_router.include_router(attachments.router)
api_router.include_router(progress.router)
api_router.include_router(audit.router)
api_router.include_router(executive.router)
api_router.include_router(exports.router)
api_router.include_router(ai.router)
