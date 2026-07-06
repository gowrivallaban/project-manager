from app.api.crud import make_project_child_router
from app.models.milestone import Milestone
from app.schemas.milestone import MilestoneCreate, MilestoneOut, MilestoneUpdate

_FIELDS = ["title", "description", "start_date", "due_date", "status", "sort_order"]

router = make_project_child_router(
    prefix_collection="milestones",
    tags=["milestones"],
    model=Milestone,
    out_schema=MilestoneOut,
    create_schema=MilestoneCreate,
    update_schema=MilestoneUpdate,
    entity_type="milestone",
    audit_fields=_FIELDS,
    label_fn=lambda r: r.title,
    order_by=[Milestone.sort_order, Milestone.due_date],
    not_found="Milestone not found",
)
