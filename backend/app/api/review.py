import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional

from app.database import get_db
from app.models.db_models import ReviewQueue, ValidationCase, AuditLog, CaseStatus
from app.models.schemas import ReviewDecision, ReviewQueueResponse

router = APIRouter(prefix="/api/review", tags=["Human Review"])


@router.get("/queue", response_model=list[ReviewQueueResponse])
def get_review_queue(
    resolved: bool = False,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    items = (
        db.query(ReviewQueue)
        .filter(ReviewQueue.is_resolved == resolved)
        .order_by(ReviewQueue.priority.asc(), ReviewQueue.created_at.asc())
        .limit(limit)
        .all()
    )
    result = []
    for item in items:
        case = db.query(ValidationCase).filter(ValidationCase.id == item.case_id).first()
        item_dict = {
            "id": item.id,
            "case_id": item.case_id,
            "priority": item.priority,
            "assigned_reviewer": item.assigned_reviewer,
            "sla_deadline": item.sla_deadline,
            "is_resolved": item.is_resolved,
            "created_at": item.created_at,
            "case": case,
        }
        result.append(item_dict)
    return result


@router.get("/queue/stats")
def queue_stats(db: Session = Depends(get_db)):
    total = db.query(ReviewQueue).filter(ReviewQueue.is_resolved == False).count()
    overdue = db.query(ReviewQueue).filter(
        ReviewQueue.is_resolved == False,
        ReviewQueue.sla_deadline < datetime.utcnow(),
    ).count()
    priority1 = db.query(ReviewQueue).filter(
        ReviewQueue.is_resolved == False,
        ReviewQueue.priority <= 2,
    ).count()
    return {"pending": total, "overdue": overdue, "critical_priority": priority1}


@router.post("/decide/{review_id}")
def submit_review_decision(
    review_id: str,
    decision: ReviewDecision,
    db: Session = Depends(get_db),
):
    review = db.query(ReviewQueue).filter(ReviewQueue.id == review_id).first()
    if not review:
        raise HTTPException(404, "Review item not found")
    if review.is_resolved:
        raise HTTPException(400, "This review item is already resolved")

    review.reviewer_decision = decision.decision
    review.reviewer_reason_code = decision.reason_code
    review.reviewer_notes = decision.notes
    review.assigned_reviewer = decision.reviewer
    review.reviewed_at = datetime.utcnow()
    review.is_resolved = True

    case = db.query(ValidationCase).filter(ValidationCase.id == review.case_id).first()
    if case:
        if decision.decision == "approved":
            case.status = CaseStatus.REVIEWED_APPROVED
        elif decision.decision == "rejected":
            case.status = CaseStatus.REVIEWED_REJECTED
        else:
            case.status = CaseStatus.HUMAN_QUEUE

    log = AuditLog(
        id=str(uuid.uuid4()),
        case_id=review.case_id,
        action="human_review_decision",
        actor=decision.reviewer,
        details={
            "decision": decision.decision,
            "reason_code": decision.reason_code,
            "notes": decision.notes,
        },
    )
    db.add(log)
    db.commit()

    from app.ws_manager import manager as ws_manager
    case_number = case.case_number if case else review.case_id[:8]
    ws_manager.broadcast_sync({
        "type": "review_decision",
        "case_number": case_number,
        "case_id": review.case_id,
        "decision": decision.decision,
        "reviewer": decision.reviewer,
    })

    return {"message": "Decision recorded", "case_id": review.case_id, "decision": decision.decision}


@router.get("/audit/{case_id}")
def get_audit_trail(case_id: str, db: Session = Depends(get_db)):
    from app.utils.pii_mask import mask_record
    logs = (
        db.query(AuditLog)
        .filter(AuditLog.case_id == case_id)
        .order_by(AuditLog.timestamp.asc())
        .all()
    )
    return [
        {
            "id": l.id,
            "action": l.action,
            "actor": l.actor,
            "details": mask_record(l.details or {}) if l.details else {},
            "timestamp": l.timestamp,
        }
        for l in logs
    ]
