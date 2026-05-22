"""
Feedback & Retraining Loop API

Operators label cases as correct/incorrect.
Labeled data can be exported as JSONL for model retraining.
"""
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.auth import get_current_user
from app.models.db_models import FeedbackLabel, ValidationCase, User

router = APIRouter(prefix="/api/feedback", tags=["Feedback & Retraining"])

VALID_DECISIONS = {"auto_approved", "soft_flagged", "human_queue", "hard_blocked",
                   "reviewed_approved", "reviewed_rejected"}


class FeedbackCreate(BaseModel):
    is_correct: bool
    correct_decision: Optional[str] = None
    label_notes: Optional[str] = None


class FeedbackResponse(BaseModel):
    id: str
    case_id: str
    is_correct: bool
    ai_decision: Optional[str]
    correct_decision: Optional[str]
    label_notes: Optional[str]
    labeled_by: str

    class Config:
        from_attributes = True


@router.post("/label/{case_id}", response_model=FeedbackResponse)
def label_case(
    case_id: str,
    data: FeedbackCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    case = db.query(ValidationCase).filter(ValidationCase.id == case_id).first()
    if not case:
        raise HTTPException(404, "Case not found")

    if data.correct_decision and data.correct_decision not in VALID_DECISIONS:
        raise HTTPException(400, f"correct_decision must be one of: {', '.join(VALID_DECISIONS)}")

    existing = db.query(FeedbackLabel).filter(FeedbackLabel.case_id == case_id).first()
    if existing:
        existing.is_correct       = data.is_correct
        existing.correct_decision = data.correct_decision
        existing.label_notes      = data.label_notes
        existing.labeled_by       = current_user.email
        db.commit()
        db.refresh(existing)
        return existing

    label = FeedbackLabel(
        case_id          = case_id,
        is_correct       = data.is_correct,
        ai_decision      = str(case.status.value) if case.status else None,
        correct_decision = data.correct_decision,
        label_notes      = data.label_notes,
        labeled_by       = current_user.email,
    )
    db.add(label)
    db.commit()
    db.refresh(label)
    return label


@router.get("/label/{case_id}", response_model=Optional[FeedbackResponse])
def get_label(case_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.query(FeedbackLabel).filter(FeedbackLabel.case_id == case_id).first()


@router.get("/stats")
def feedback_stats(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    total     = db.query(FeedbackLabel).count()
    correct   = db.query(FeedbackLabel).filter(FeedbackLabel.is_correct == True).count()
    incorrect = total - correct

    # Breakdown: where AI was wrong, what should it have been
    corrections = (
        db.query(FeedbackLabel.ai_decision, FeedbackLabel.correct_decision)
        .filter(FeedbackLabel.is_correct == False)
        .all()
    )
    confusion = {}
    for ai, human in corrections:
        key = f"{ai or 'unknown'} → {human or 'unknown'}"
        confusion[key] = confusion.get(key, 0) + 1

    return {
        "total_labeled":    total,
        "correct":          correct,
        "incorrect":        incorrect,
        "ai_accuracy_pct":  round(correct / total * 100, 1) if total else 0.0,
        "correction_rate_pct": round(incorrect / total * 100, 1) if total else 0.0,
        "top_corrections":  dict(sorted(confusion.items(), key=lambda x: -x[1])[:10]),
    }


@router.get("/export")
def export_training_data(
    mask_pii: bool = True,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """
    Export labeled cases as JSONL (newline-delimited JSON).
    Each line is one training example with full case features + human label.
    Use this file to retrain or fine-tune your validation models.

    Set mask_pii=false (admin only) to include raw plate numbers and identifiers.
    """
    from app.utils.pii_mask import mask_plate, mask_email
    labels = db.query(FeedbackLabel).order_by(FeedbackLabel.created_at).all()
    case_ids = [lb.case_id for lb in labels]
    cases = {c.id: c for c in db.query(ValidationCase).filter(ValidationCase.id.in_(case_ids)).all()}

    lines = []
    for lb in labels:
        case = cases.get(lb.case_id)
        if not case:
            continue

        plate = case.detected_plate
        labeled_by = lb.labeled_by
        if mask_pii:
            plate = mask_plate(plate) if plate else None
            labeled_by = mask_email(labeled_by) if labeled_by and "@" in labeled_by else (labeled_by[:3] + "···" if labeled_by else None)

        record = {
            # Identity (case_id retained for traceability)
            "case_id":           case.id,
            "case_number":       case.case_number,
            # Input features
            "input_type":        str(case.input_type.value) if case.input_type else None,
            "country_code":      case.country_code,
            "detected_plate":    plate,
            "detected_make":     case.detected_make,
            "detected_model":    case.detected_model,
            "detected_color":    case.detected_color,
            "detected_vehicle_type": case.detected_vehicle_type,
            # Scores (features for retraining)
            "confidence_score":  case.confidence_score,
            "score_lpr":         case.score_lpr,
            "score_doc_parse":   case.score_doc_parse,
            "score_cross_ref":   case.score_cross_ref,
            "score_visual":      case.score_visual,
            "flags":             case.flags or [],
            "flag_count":        len(case.flags or []),
            "is_duplicate":      case.is_duplicate,
            # Labels
            "ai_decision":       lb.ai_decision,
            "is_correct":        lb.is_correct,
            "correct_decision":  lb.correct_decision,
            "label_notes":       lb.label_notes,
            "labeled_by":        labeled_by,
            "pii_masked":        mask_pii,
        }
        lines.append(json.dumps(record, default=str))

    content = "\n".join(lines)
    return StreamingResponse(
        iter([content]),
        media_type="application/x-ndjson",
        headers={
            "Content-Disposition": 'attachment; filename="tvvs-training-data.jsonl"',
            "X-Record-Count": str(len(lines)),
            "X-PII-Masked": str(mask_pii).lower(),
        },
    )


@router.get("/list", response_model=list[FeedbackResponse])
def list_labels(
    limit: int = 50,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    return db.query(FeedbackLabel).order_by(FeedbackLabel.created_at.desc()).limit(limit).all()
