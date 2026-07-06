from app.api.crud import make_project_child_router
from app.models.impacted_application import ImpactedApplication
from app.schemas.impacted_application import (
    ImpactedApplicationCreate,
    ImpactedApplicationOut,
    ImpactedApplicationUpdate,
)

_FIELDS = [
    "product_name", "seal_id", "product_owner_name", "product_owner_employee_id",
    "tech_lead_name", "tech_lead_employee_id", "architect_lead_name",
    "architect_lead_employee_id", "notes",
]

router = make_project_child_router(
    prefix_collection="impacted-applications",
    tags=["impacted-applications"],
    model=ImpactedApplication,
    out_schema=ImpactedApplicationOut,
    create_schema=ImpactedApplicationCreate,
    update_schema=ImpactedApplicationUpdate,
    entity_type="impacted_application",
    audit_fields=_FIELDS,
    label_fn=lambda r: f"{r.product_name} ({r.seal_id})",
    order_by=[ImpactedApplication.product_name],
    not_found="Impacted application not found",
)
