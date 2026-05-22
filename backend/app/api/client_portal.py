"""
Client Portal API

External clients log in with role='client' and can only see cases belonging
to their organisation (client_org).  They can also submit new cases.
"""
import os
import shutil
import uuid

from fastapi import APIRouter, Depends, HTTPException, File, Form, UploadFile, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.auth import get_current_user
from app.config import settings
from app.models.db_models import ValidationCase, CaseStatus, InputType, User
from app.models.schemas import ValidationCaseResponse
from app.utils.helpers import generate_case_number, allowed_file

router = APIRouter(prefix="/api/client", tags=["Client Portal"])


def _require_client(current_user: User = Depends(get_current_user)) -> User:
    if current_user.role not in ("client", "admin"):
        raise HTTPException(403, "Client portal access only")
    return current_user


@router.get("/cases", response_model=list[ValidationCaseResponse])
def client_cases(
    status: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_client),
):
    """Return cases scoped to the client's organisation."""
    q = db.query(ValidationCase)
    if current_user.role == "client":
        if not current_user.client_org:
            return []
        q = q.filter(ValidationCase.client_org == current_user.client_org)
    if status:
        q = q.filter(ValidationCase.status == status)
    return q.order_by(ValidationCase.created_at.desc()).offset(offset).limit(limit).all()


@router.get("/cases/{case_id}", response_model=ValidationCaseResponse)
def client_case_detail(
    case_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_client),
):
    case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")
    if current_user.role == "client" and case.client_org != current_user.client_org:
        raise HTTPException(403, "Access denied")
    return case


@router.post("/submit", response_model=ValidationCaseResponse)
async def client_submit_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    country_code: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_client),
):
    """Client file submission — cases are automatically tagged with client_org."""
    check = allowed_file(file.filename)
    if not check["allowed"]:
        raise HTTPException(400, f"File type {check['extension']} not supported")

    case_id = str(uuid.uuid4())
    case_number = generate_case_number()

    ext = check["extension"]
    save_dir = os.path.join(settings.UPLOAD_DIR, check["input_type"] + "s")
    os.makedirs(save_dir, exist_ok=True)
    save_path = os.path.join(save_dir, f"{case_id}{ext}")

    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    case = ValidationCase(
        id=case_id,
        case_number=case_number,
        input_type=InputType(check["input_type"]),
        country_code=country_code.upper() if country_code else None,
        file_path=save_path,
        original_filename=file.filename,
        status=CaseStatus.PENDING,
        submitted_by=current_user.id,
        client_org=current_user.client_org,
    )
    db.add(case)
    db.commit()
    db.refresh(case)

    background_tasks.add_task(_process_case_bg, case_id)
    return case


def _process_case_bg(case_id: str):
    from app.api.validation import _process_case
    _process_case(case_id, None)


@router.get("/stats")
def client_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(_require_client),
):
    """Summary statistics for the client's cases."""
    q = db.query(ValidationCase)
    if current_user.role == "client":
        if not current_user.client_org:
            return {"total": 0}
        q = q.filter(ValidationCase.client_org == current_user.client_org)

    total = q.count()
    approved = q.filter(ValidationCase.status.in_([
        CaseStatus.AUTO_APPROVED, CaseStatus.SOFT_FLAGGED, CaseStatus.REVIEWED_APPROVED
    ])).count()
    pending = q.filter(ValidationCase.status.in_([
        CaseStatus.PENDING, CaseStatus.PROCESSING, CaseStatus.HUMAN_QUEUE
    ])).count()
    blocked = q.filter(ValidationCase.status.in_([
        CaseStatus.HARD_BLOCKED, CaseStatus.REVIEWED_REJECTED
    ])).count()

    return {
        "client_org": current_user.client_org,
        "total": total,
        "approved": approved,
        "pending_review": pending,
        "blocked": blocked,
        "approval_rate": round(approved / total * 100, 1) if total else 0.0,
    }
