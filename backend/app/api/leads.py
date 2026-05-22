from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
from app.database import get_db
from app.models.db_models import Lead
from app.models.schemas import LeadResponse

router = APIRouter(prefix="/api/leads", tags=["Leads"])


@router.get("/", response_model=list[LeadResponse])
def list_leads(
    priority: Optional[str] = None,
    status: Optional[str] = None,
    country: Optional[str] = None,
    limit: int = 100,
    db: Session = Depends(get_db),
):
    q = db.query(Lead)
    if priority:
        q = q.filter(Lead.priority == priority)
    if status:
        q = q.filter(Lead.status == status)
    if country:
        q = q.filter(Lead.country.ilike(f"%{country}%"))
    return q.order_by(Lead.total_score.desc()).limit(limit).all()


@router.get("/stats")
def lead_stats(db: Session = Depends(get_db)):
    total = db.query(Lead).count()
    hot = db.query(Lead).filter(Lead.priority == "hot").count()
    warm = db.query(Lead).filter(Lead.priority == "warm").count()
    cold = db.query(Lead).filter(Lead.priority == "cold").count()
    contacted = db.query(Lead).filter(Lead.status == "contacted").count()
    avg_score = db.query(Lead).with_entities(
        __import__("sqlalchemy").func.avg(Lead.total_score)
    ).scalar() or 0
    return {
        "total": total,
        "hot": hot,
        "warm": warm,
        "cold": cold,
        "contacted": contacted,
        "avg_score": round(float(avg_score), 1),
    }


@router.patch("/{lead_id}/status")
def update_lead_status(
    lead_id: str,
    status: str,
    notes: Optional[str] = None,
    db: Session = Depends(get_db),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(404, "Lead not found")
    lead.status = status
    if notes:
        lead.notes = notes
    db.commit()
    return {"message": "Updated", "lead_id": lead_id, "status": status}


@router.patch("/{lead_id}/notes")
def update_lead_notes(
    lead_id: str,
    notes: str,
    db: Session = Depends(get_db),
):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(404, "Lead not found")
    lead.notes = notes
    db.commit()
    return {"message": "Notes updated", "lead_id": lead_id}


@router.get("/{lead_id}", response_model=LeadResponse)
def get_lead(lead_id: str, db: Session = Depends(get_db)):
    lead = db.query(Lead).filter(Lead.id == lead_id).first()
    if not lead:
        raise HTTPException(404, "Lead not found")
    return lead
