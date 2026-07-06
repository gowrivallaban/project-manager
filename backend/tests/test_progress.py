"""Manual progress: percent_complete override wins, else YAML status→percent,
and the project percent is the mean of its deliverables."""

from app.core.config import get_config
from app.services.progress import _manual_percent
from app.models.project import Deliverable


def _deliverable(status="not_started", percent=None):
    return Deliverable(kind="epic", title="x", status=status, percent_complete=percent, sort_order=0)


def test_manual_override_wins():
    cfg = get_config()
    assert _manual_percent(cfg, _deliverable(status="not_started", percent=73)) == 73


def test_status_maps_to_yaml_percent():
    cfg = get_config()
    # done → 100, not_started → 0 per the seeded epic_statuses mapping.
    assert _manual_percent(cfg, _deliverable(status="done")) == cfg.epic_status_percent("done")
    assert _manual_percent(cfg, _deliverable(status="not_started")) == cfg.epic_status_percent(
        "not_started"
    )


def test_compute_progress_is_mean(db_session):
    from app.services.progress import compute_progress
    from sqlalchemy import select
    from app.models.project import Project

    project = db_session.scalar(select(Project).where(Project.name == "Payments Revamp"))
    if project is None:
        return
    prog = compute_progress(db_session, project.id)
    assert 0 <= prog.percent <= 100
    if prog.items:
        assert prog.percent == round(sum(i.percent for i in prog.items) / len(prog.items))
