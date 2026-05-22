"""Evidence document management — original submission files + additional attachments."""
import os
import shutil
import mimetypes
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.auth import get_current_user
from app.config import settings
from app.models.db_models import CaseDocument, ValidationCase, User, gen_uuid

router = APIRouter(prefix="/api/documents", tags=["Evidence Documents"])

DOC_TYPES = {"evidence", "screenshot", "permit", "report", "other"}
MAX_MB = 50
IMAGE_MIMES = {"image/jpeg", "image/png", "image/gif", "image/webp", "image/bmp"}


# ── Original submission file ─────────────────────────────────────────────────

@router.get("/primary/{case_id}")
def get_primary_file(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Stream the original file that was uploaded for this validation case."""
    case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")
    if not case.file_path or not os.path.exists(case.file_path):
        raise HTTPException(404, "Primary file not found on disk")

    mime, _ = mimetypes.guess_type(case.file_path)
    mime = mime or "application/octet-stream"
    filename = case.original_filename or os.path.basename(case.file_path)
    return FileResponse(
        path=case.file_path,
        media_type=mime,
        filename=filename,
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


# ── Attached evidence documents ──────────────────────────────────────────────

@router.get("/case/{case_id}")
def list_documents(
    case_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """List all evidence documents attached to a case."""
    docs = (
        db.query(CaseDocument)
        .filter(CaseDocument.case_id == case_id)
        .order_by(CaseDocument.created_at)
        .all()
    )
    return [_doc_dict(d) for d in docs]


@router.post("/upload/{case_id}", status_code=201)
async def upload_document(
    case_id: str,
    file: UploadFile = File(...),
    doc_type: str = Form("evidence"),
    description: str = Form(""),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Upload an evidence document and attach it to a case."""
    case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")

    if doc_type not in DOC_TYPES:
        doc_type = "other"

    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_MB:
        raise HTTPException(413, f"File exceeds {MAX_MB} MB limit")

    mime, _ = mimetypes.guess_type(file.filename or "")
    mime = mime or "application/octet-stream"

    save_dir = os.path.join(settings.UPLOAD_DIR, "evidence", case_id)
    os.makedirs(save_dir, exist_ok=True)

    doc_id = gen_uuid()
    ext = os.path.splitext(file.filename or "")[1] or ""
    save_path = os.path.join(save_dir, f"{doc_id}{ext}")
    with open(save_path, "wb") as f:
        f.write(content)

    doc = CaseDocument(
        id=doc_id,
        case_id=case_id,
        doc_type=doc_type,
        original_filename=file.filename or "upload",
        file_path=save_path,
        file_size_bytes=len(content),
        mime_type=mime,
        description=description or None,
        uploaded_by=current_user.email,
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return _doc_dict(doc)


@router.get("/file/{doc_id}")
def download_document(
    doc_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Stream / download an attached evidence document."""
    doc = db.query(CaseDocument).filter(CaseDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    if not os.path.exists(doc.file_path):
        raise HTTPException(404, "File missing from disk")

    mime = doc.mime_type or "application/octet-stream"
    disposition = "inline" if mime in IMAGE_MIMES or mime == "application/pdf" else "attachment"
    return FileResponse(
        path=doc.file_path,
        media_type=mime,
        filename=doc.original_filename,
        headers={"Content-Disposition": f'{disposition}; filename="{doc.original_filename}"'},
    )


@router.delete("/{doc_id}", status_code=204)
def delete_document(
    doc_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    doc = db.query(CaseDocument).filter(CaseDocument.id == doc_id).first()
    if not doc:
        raise HTTPException(404, "Document not found")
    # Only admin or the uploader can delete
    if current_user.role != "admin" and doc.uploaded_by != current_user.email:
        raise HTTPException(403, "Not authorised")
    try:
        if os.path.exists(doc.file_path):
            os.remove(doc.file_path)
    except OSError:
        pass
    db.delete(doc)
    db.commit()


# ── helpers ──────────────────────────────────────────────────────────────────

def _doc_dict(d: CaseDocument) -> dict:
    mime = d.mime_type or "application/octet-stream"
    return {
        "id": d.id,
        "case_id": d.case_id,
        "doc_type": d.doc_type,
        "original_filename": d.original_filename,
        "file_size_bytes": d.file_size_bytes,
        "mime_type": mime,
        "is_image": mime in IMAGE_MIMES,
        "is_pdf": mime == "application/pdf",
        "description": d.description,
        "uploaded_by": d.uploaded_by,
        "created_at": d.created_at.isoformat() if d.created_at else None,
    }
