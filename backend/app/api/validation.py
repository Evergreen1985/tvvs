import os
import json
import time
import uuid
import shutil
from fastapi import APIRouter, Depends, File, Form, UploadFile, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.config import settings
from app.models.db_models import ValidationCase, ReviewQueue, AuditLog, CaseStatus, InputType
from app.models.schemas import ValidationCaseResponse
from app.utils.helpers import generate_case_number, allowed_file, safe_float

router = APIRouter(prefix="/api/validation", tags=["Validation"])


def _process_case(case_id: str, db_session_factory):
    from app.database import SessionLocal
    db = SessionLocal()
    try:
        case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
        if not case:
            return

        case.status = CaseStatus.PROCESSING
        db.commit()

        t_start = time.time()

        score_lpr = 0.5
        score_doc = 0.5
        score_cross_ref = 0.5
        score_visual = 0.5
        extracted_fields = {}
        plate_text = None
        make = None
        model_name = None
        color = None
        vtype = None
        validation_result = {}
        flags = []

        # ── IMAGE processing ─────────────────────────────────────────────
        if case.input_type in (InputType.IMAGE, InputType.VIDEO_FRAME) and case.file_path:
            from app.modules.lpr_engine import run_lpr, classify_vehicle
            lpr = run_lpr(case.file_path, case.country_code)
            plate_text = lpr.get("plate_text")
            score_lpr = lpr.get("confidence", 0.5)
            score_visual = lpr.get("image_quality", {}).get("score", 0.5)

            vehicle = classify_vehicle(case.file_path)
            make = vehicle.get("make")
            model_name = vehicle.get("model")
            color = vehicle.get("color")
            vtype = vehicle.get("type")

            score_doc = 0.0

        # ── PDF processing ────────────────────────────────────────────────
        elif case.input_type == InputType.PDF and case.file_path:
            from app.modules.document_parser import parse_pdf_document
            parsed = parse_pdf_document(case.file_path, case.country_code)
            extracted_fields = parsed.get("fields", {})
            score_doc = parsed.get("confidence", 0.5)
            plate_text = extracted_fields.get("plate_number")
            score_lpr = 0.7 if plate_text else 0.3
            score_visual = 0.0

        # ── STRUCTURED record processing ──────────────────────────────────
        elif case.input_type == InputType.STRUCTURED and case.structured_data:
            from app.modules.document_parser import parse_structured_record
            parsed = parse_structured_record(case.structured_data, case.country_code)
            extracted_fields = parsed.get("fields", {})
            score_doc = parsed.get("confidence", 0.7)
            plate_text = (
                case.structured_data.get("plate_number")
                or case.structured_data.get("plate")
                or extracted_fields.get("plate_number")
            )
            score_lpr = 0.85 if plate_text else 0.3
            score_visual = 0.0

        # ── Cross-reference + full validation ────────────────────────────
        from app.modules.validation_engine import run_full_validation
        vin = extracted_fields.get("vin") or (case.structured_data or {}).get("vin")
        owner = extracted_fields.get("owner_name") or (case.structured_data or {}).get("owner_name")

        validation_result = run_full_validation(
            plate=plate_text,
            country_code=case.country_code,
            extracted_fields=extracted_fields or case.structured_data,
            vin=vin,
            owner_name=owner,
            detected_make=make,
            detected_color=color,
        )

        score_cross_ref = validation_result["layer2"]["score"]
        flags = validation_result["all_flags"]

        # ── Fraud & anomaly detection ─────────────────────────────────────
        from app.modules.fraud_detector import run_fraud_checks
        fraud_flags = run_fraud_checks(
            file_path=case.file_path,
            input_type=case.input_type.value,
            extracted_fields=extracted_fields,
            structured_data=case.structured_data,
        )
        flags = flags + fraud_flags

        # ── Confidence scoring ────────────────────────────────────────────
        from app.modules.confidence_scorer import (
            compute_confidence_score, get_sla_minutes, get_review_priority
        )
        scoring = compute_confidence_score(
            score_lpr=score_lpr,
            score_doc=score_doc,
            score_cross_ref=score_cross_ref,
            score_visual=score_visual,
            country_code=case.country_code,
            validation_composite=validation_result["composite_score"],
            has_critical_alert=validation_result["has_critical_alert"],
            flags=flags,
        )

        # ── Map to DB status ──────────────────────────────────────────────
        status_map = {
            "auto_approved": CaseStatus.AUTO_APPROVED,
            "soft_flagged": CaseStatus.SOFT_FLAGGED,
            "human_queue": CaseStatus.HUMAN_QUEUE,
            "hard_blocked": CaseStatus.HARD_BLOCKED,
        }
        new_status = status_map.get(scoring["decision"], CaseStatus.HUMAN_QUEUE)

        processing_ms = int((time.time() - t_start) * 1000)

        case.status = new_status
        case.detected_plate = plate_text
        case.detected_make = make
        case.detected_model = model_name
        case.detected_color = color
        case.detected_vehicle_type = vtype
        case.extracted_fields = extracted_fields
        case.score_lpr = score_lpr
        case.score_doc_parse = score_doc
        case.score_cross_ref = score_cross_ref
        case.score_visual = score_visual
        case.confidence_score = scoring["final_score"]
        case.validation_layers = {
            "layer1": validation_result["layer1"],
            "layer2": validation_result["layer2"],
            "layer3": validation_result["layer3"],
            "scoring": scoring,
        }
        # ── Duplicate detection ───────────────────────────────────────────
        from app.modules.duplicate_detector import check_duplicate
        from app.modules.flag_definitions import make_flag, flag_code as get_flag_code
        dup_check = check_duplicate(
            plate=plate_text or "",
            country_code=case.country_code or "",
            db=db,
            exclude_case_id=case.id,
        )
        existing_codes = {get_flag_code(f) for f in flags}
        if dup_check["is_duplicate"] and "DUPLICATE_RECORD" not in existing_codes:
            flags.append(make_flag("DUPLICATE_RECORD"))

        # ── LLM / rule-based reasoning summary ───────────────────────────
        from app.modules.llm_reasoning import generate_reasoning_summary
        reasoning = generate_reasoning_summary(
            plate=plate_text,
            country=case.country_code,
            confidence=scoring["final_score"],
            status=scoring["decision"],
            flags=flags,
            scores=scoring["components"],
            is_duplicate=dup_check["is_duplicate"],
            vtype=vtype,
        )

        case.flags = flags
        case.decision_reason = scoring["reason"]
        case.reasoning_summary = reasoning
        case.is_duplicate = dup_check["is_duplicate"]
        case.duplicate_of = dup_check.get("duplicate_of")
        case.processing_time_ms = processing_ms
        db.commit()

        # ── Create review queue entry if needed ───────────────────────────
        if new_status in (CaseStatus.HUMAN_QUEUE, CaseStatus.HARD_BLOCKED, CaseStatus.SOFT_FLAGGED):
            sla_minutes = get_sla_minutes(scoring["routing"])
            priority = get_review_priority(scoring["routing"], flags)
            review = ReviewQueue(
                id=str(uuid.uuid4()),
                case_id=case.id,
                priority=priority,
                sla_deadline=datetime.utcnow() + timedelta(minutes=sla_minutes) if sla_minutes else None,
            )
            db.add(review)
            db.commit()

        # ── Audit log ─────────────────────────────────────────────────────
        log = AuditLog(
            id=str(uuid.uuid4()),
            case_id=case.id,
            action="processing_complete",
            actor="system",
            details={
                "decision": scoring["decision"],
                "confidence": scoring["final_score"],
                "flags": flags,
                "processing_ms": processing_ms,
            },
        )
        db.add(log)
        db.commit()

        # ── Broadcast result ──────────────────────────────────────────────
        from app.ws_manager import manager as ws_manager
        ws_manager.broadcast_sync({
            "type": "case_processed",
            "case_number": case.case_number,
            "case_id": case.id,
            "status": new_status.value,
            "confidence": round(scoring["final_score"] * 100, 1),
            "flags": len(flags),
            "plate": plate_text,
        })

    except Exception as e:
        db.rollback()
        case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
        if case:
            case.status = CaseStatus.HUMAN_QUEUE
            case.decision_reason = f"Processing error: {str(e)}"
            db.commit()
    finally:
        db.close()


@router.post("/submit/file", response_model=ValidationCaseResponse)
async def submit_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    country_code: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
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
    )
    db.add(case)
    db.commit()
    db.refresh(case)

    background_tasks.add_task(_process_case, case_id, None)

    from app.ws_manager import manager as ws_manager
    ws_manager.broadcast_sync({
        "type": "new_case",
        "case_number": case_number,
        "case_id": case_id,
        "filename": file.filename,
        "input_type": check["input_type"],
    })

    return case


@router.post("/submit/structured", response_model=ValidationCaseResponse)
async def submit_structured(
    background_tasks: BackgroundTasks,
    data: dict,
    db: Session = Depends(get_db),
):
    case_id = str(uuid.uuid4())
    case_number = generate_case_number()
    country_code = data.get("country_code", data.get("country", "USA")).upper()

    case = ValidationCase(
        id=case_id,
        case_number=case_number,
        input_type=InputType.STRUCTURED,
        country_code=country_code,
        structured_data=data,
        status=CaseStatus.PENDING,
    )
    db.add(case)
    db.commit()
    db.refresh(case)

    background_tasks.add_task(_process_case, case_id, None)
    return case


@router.get("/case/{case_id}", response_model=ValidationCaseResponse)
def get_case(case_id: str, db: Session = Depends(get_db)):
    case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")
    return case


@router.patch("/case/{case_id}/notes")
def update_case_notes(case_id: str, notes: str, db: Session = Depends(get_db)):
    case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")
    case.notes = notes
    db.commit()
    return {"message": "Notes updated", "case_id": case_id}


@router.get("/cases", response_model=list[ValidationCaseResponse])
def list_cases(
    status: Optional[str] = None,
    country_code: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(ValidationCase)
    if status:
        q = q.filter(ValidationCase.status == status)
    if country_code:
        q = q.filter(ValidationCase.country_code == country_code.upper())
    return q.order_by(ValidationCase.created_at.desc()).offset(offset).limit(limit).all()


@router.post("/submit/bulk")
async def submit_bulk(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    country_code: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    """Bulk upload CSV or Excel file. Each row becomes one validation case."""
    import pandas as pd
    from io import BytesIO

    ext = (file.filename or "").rsplit(".", 1)[-1].lower()
    if ext not in ("csv", "xlsx", "xls"):
        raise HTTPException(400, "Only CSV (.csv) and Excel (.xlsx/.xls) files are supported")

    content = await file.read()
    buf = BytesIO(content)
    try:
        df = pd.read_csv(buf) if ext == "csv" else pd.read_excel(buf)
    except Exception as e:
        raise HTTPException(400, f"Could not parse file: {e}")

    if len(df) == 0:
        raise HTTPException(400, "File contains no rows")
    if len(df) > 1000:
        raise HTTPException(400, "Maximum 1000 records per bulk upload")

    created_ids = []
    skipped = 0

    for _, row in df.iterrows():
        record = {k: v for k, v in row.dropna().to_dict().items()}
        if not record:
            skipped += 1
            continue

        cc = str(
            record.get("country_code") or record.get("country") or country_code or "AUS"
        ).upper()

        case_id = str(uuid.uuid4())
        case = ValidationCase(
            id=case_id,
            case_number=generate_case_number(),
            input_type=InputType.STRUCTURED,
            country_code=cc,
            structured_data=record,
            original_filename=file.filename,
            status=CaseStatus.PENDING,
        )
        db.add(case)
        created_ids.append(case_id)

    db.commit()

    # Use the async processing queue for bulk submissions
    from app.modules.processing_queue import queue_manager
    for cid in created_ids:
        queue_manager.enqueue_sync(cid)

    return {
        "message": f"{len(created_ids)} records queued for processing",
        "total_rows": len(df),
        "queued": len(created_ids),
        "skipped": skipped,
        "case_ids": created_ids,
    }
