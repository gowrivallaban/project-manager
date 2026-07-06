import io

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status
from fastapi.responses import StreamingResponse

from app.core.config import get_config
from app.core.deps import DB, AdminUser, CurrentUser
from app.models.solution_intent import Attachment, SolutionIntent
from app.services.audit import record_audit
from app.services.storage import build_key, get_storage
from app.services.storage.base import extension_of
from app.schemas.solution_intent import AttachmentOut

router = APIRouter(tags=["attachments"])


def _intent_or_404(db, project_id: int, intent_id: int) -> SolutionIntent:
    si = db.get(SolutionIntent, intent_id)
    if si is None or si.project_id != project_id:
        raise HTTPException(status_code=404, detail="Solution intent not found")
    return si


@router.post(
    "/projects/{project_id}/solution-intents/{intent_id}/attachments",
    response_model=AttachmentOut,
    status_code=status.HTTP_201_CREATED,
)
def upload_attachment(
    project_id: int,
    intent_id: int,
    admin: AdminUser,
    db: DB,
    file: UploadFile = File(...),
    diagram_level: str = Form(...),
) -> AttachmentOut:
    cfg = get_config()
    si = _intent_or_404(db, project_id, intent_id)

    if diagram_level not in cfg.diagram_level_values():
        raise HTTPException(
            status_code=422,
            detail=f"diagram_level must be one of {cfg.diagram_level_values()}",
        )
    filename = file.filename or "upload"
    ext = extension_of(filename)
    if ext not in cfg.storage.allowed_extensions:
        raise HTTPException(
            status_code=422,
            detail=f"File type .{ext} not allowed (allowed: {cfg.storage.allowed_extensions})",
        )

    contents = file.file.read()
    max_bytes = cfg.storage.max_upload_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=413, detail=f"File exceeds {cfg.storage.max_upload_mb} MB limit"
        )

    key = build_key(
        cfg, project_id=project_id, intent_id=intent_id, diagram_level=diagram_level,
        filename=filename,
    )
    storage = get_storage()
    storage.save(io.BytesIO(contents), key, file.content_type or "application/octet-stream")

    attachment = Attachment(
        solution_intent_id=intent_id,
        diagram_level=diagram_level,
        original_filename=filename,
        content_type=file.content_type,
        size_bytes=len(contents),
        storage_key=key,
        uploaded_by=admin.id,
    )
    db.add(attachment)
    try:
        db.flush()
        record_audit(
            db, actor=admin, action="create", entity_type="attachment",
            entity_id=attachment.id, entity_label=f"{diagram_level}: {filename}",
            project_id=project_id, changes={"snapshot": {"diagram_level": diagram_level, "filename": filename}},
        )
        db.commit()
    except Exception:
        db.rollback()
        storage.delete(key)  # best-effort cleanup of the orphaned object
        raise HTTPException(status_code=500, detail="Failed to record attachment")
    db.refresh(attachment)
    return AttachmentOut.model_validate(attachment)


@router.get("/attachments/{attachment_id}/download")
def download_attachment(attachment_id: int, _: CurrentUser, db: DB) -> StreamingResponse:
    attachment = db.get(Attachment, attachment_id)
    if attachment is None:
        raise HTTPException(status_code=404, detail="Attachment not found")
    stream = get_storage().open(attachment.storage_key)
    return StreamingResponse(
        stream,
        media_type=attachment.content_type or "application/octet-stream",
        headers={
            "Content-Disposition": f'attachment; filename="{attachment.original_filename}"'
        },
    )


@router.delete("/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_attachment(attachment_id: int, admin: AdminUser, db: DB) -> None:
    attachment = db.get(Attachment, attachment_id)
    if attachment is None:
        raise HTTPException(status_code=404, detail="Attachment not found")
    si = db.get(SolutionIntent, attachment.solution_intent_id)
    key = attachment.storage_key
    record_audit(
        db, actor=admin, action="delete", entity_type="attachment", entity_id=attachment.id,
        entity_label=attachment.original_filename,
        project_id=si.project_id if si else None,
        changes={"snapshot": {"filename": attachment.original_filename}},
    )
    db.delete(attachment)
    db.commit()
    get_storage().delete(key)
