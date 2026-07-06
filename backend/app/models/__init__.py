# Import every model module here so Alembic autogenerate and Base.metadata
# always see the full schema. Populated as models are added phase by phase.
from app.models.user import User  # noqa: F401
from app.models.project import Deliverable, Project, RagHistory  # noqa: F401
from app.models.audit import AuditLog  # noqa: F401
from app.models.impacted_application import ImpactedApplication  # noqa: F401
from app.models.meeting import Meeting, MeetingActionItem  # noqa: F401
from app.models.milestone import Milestone  # noqa: F401
from app.models.risk import RiskBlocker, risk_impacted_applications  # noqa: F401
from app.models.status import StatusUpdate  # noqa: F401
from app.models.solution_intent import Attachment, SolutionIntent  # noqa: F401
