from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse, RedirectResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import os

from app.database import get_db
from app.models.db_models import DemoRequest, DemoServiceType, DemoStatus
from app.auth import require_role

router = APIRouter(prefix="/api/demo", tags=["Demo"])


# ── Public booking endpoint (no auth) ─────────────────────────────────────────

class DemoBookingIn(BaseModel):
    name: str
    email: str
    organization: str
    phone: Optional[str] = None
    service_type: DemoServiceType
    preferred_date: str    # YYYY-MM-DD
    preferred_time: str    # HH:MM
    timezone: str = "UTC"
    message: Optional[str] = None


@router.post("/request", status_code=201)
def submit_demo_request(data: DemoBookingIn, db: Session = Depends(get_db)):
    req = DemoRequest(**data.model_dump())
    db.add(req)
    db.commit()
    db.refresh(req)
    return {"id": req.id, "message": "Demo request received. We'll confirm your slot within 24 hours!"}


# ── Admin endpoints ────────────────────────────────────────────────────────────

@router.get("/requests")
def list_demo_requests(
    status: Optional[str] = None,
    current_user=Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    q = db.query(DemoRequest)
    if status:
        q = q.filter(DemoRequest.status == status)
    return q.order_by(DemoRequest.created_at.desc()).all()


@router.get("/requests/{demo_id}")
def get_demo_request(
    demo_id: str,
    current_user=Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    req = db.query(DemoRequest).filter(DemoRequest.id == demo_id).first()
    if not req:
        raise HTTPException(404, "Demo request not found")
    return req


class StatusUpdate(BaseModel):
    status: str


@router.patch("/requests/{demo_id}")
def update_demo_status(
    demo_id: str,
    data: StatusUpdate,
    current_user=Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    req = db.query(DemoRequest).filter(DemoRequest.id == demo_id).first()
    if not req:
        raise HTTPException(404, "Demo request not found")
    req.status = data.status
    db.commit()
    return {"id": req.id, "status": req.status}


# ── Schedule Google Meet ───────────────────────────────────────────────────────

@router.post("/requests/{demo_id}/schedule")
def schedule_meeting(
    demo_id: str,
    current_user=Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    req = db.query(DemoRequest).filter(DemoRequest.id == demo_id).first()
    if not req:
        raise HTTPException(404, "Demo request not found")

    try:
        from app.modules.google_calendar import schedule_demo_meeting
        from app.config import settings
    except ImportError:
        raise HTTPException(501, "Google Calendar libraries not installed")

    try:
        start_dt = datetime.strptime(f"{req.preferred_date} {req.preferred_time}", "%Y-%m-%d %H:%M")
    except ValueError:
        raise HTTPException(400, "Invalid preferred_date or preferred_time format")

    _LABELS = {
        "vehicle_validation": "Vehicle Validation System",
        "traffic_studies": "Traffic Studies Platform",
        "analytics": "Analytics & Reporting",
        "full_suite": "Full TVVS Suite",
    }
    label = _LABELS.get(req.service_type, "TVVS Platform")

    result = schedule_demo_meeting(
        title=f"TVVS Demo — {label} for {req.organization}",
        description=(
            f"Demo of {label} for {req.name} ({req.organization}).\n\n"
            f"{('Notes: ' + req.message) if req.message else ''}\n\n"
            "Meeting organised by TVVS Demo Team."
        ),
        attendee_email=req.email,
        start_dt=start_dt,
        duration_minutes=settings.DEMO_DURATION_MINUTES,
    )

    if "error" in result:
        if result["error"] == "not_authorized":
            return {"status": "needs_auth", "auth_url": result["auth_url"]}
        raise HTTPException(500, result.get("message", "Google Calendar error"))

    req.meet_link = result["meet_link"]
    req.calendar_event_id = result["event_id"]
    req.status = DemoStatus.SCHEDULED
    db.commit()

    return {"status": "scheduled", "meet_link": req.meet_link, "event_id": req.calendar_event_id}


# ── PPT generation ─────────────────────────────────────────────────────────────

@router.post("/requests/{demo_id}/ppt")
def generate_ppt(
    demo_id: str,
    current_user=Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    req = db.query(DemoRequest).filter(DemoRequest.id == demo_id).first()
    if not req:
        raise HTTPException(404, "Demo request not found")

    try:
        from app.modules.ppt_generator import generate_demo_ppt
        from app.config import settings
    except ImportError:
        raise HTTPException(501, "python-pptx not installed")

    ppt_dir = os.path.join(settings.UPLOAD_DIR, "demo_ppts")
    os.makedirs(ppt_dir, exist_ok=True)
    output_path = os.path.join(ppt_dir, f"demo_{demo_id}.pptx")

    generate_demo_ppt(
        service_type=req.service_type,
        client_name=req.organization,
        output_path=output_path,
    )

    req.ppt_path = output_path
    db.commit()

    return {"ppt_url": f"/api/demo/requests/{demo_id}/ppt/download"}


@router.get("/requests/{demo_id}/ppt/download")
def download_ppt(
    demo_id: str,
    current_user=Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    req = db.query(DemoRequest).filter(DemoRequest.id == demo_id).first()
    if not req or not req.ppt_path:
        raise HTTPException(404, "PPT not generated yet — call POST /ppt first")
    if not os.path.exists(req.ppt_path):
        raise HTTPException(404, "PPT file missing from disk")

    safe_name = req.organization.replace(" ", "_").replace("/", "-")
    return FileResponse(
        req.ppt_path,
        filename=f"TVVS_Demo_{safe_name}.pptx",
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
    )


# ── Transcript & Claude AI analysis ───────────────────────────────────────────

class TranscriptIn(BaseModel):
    transcript: str


@router.post("/requests/{demo_id}/analyze")
def analyze_transcript(
    demo_id: str,
    data: TranscriptIn,
    current_user=Depends(require_role("admin")),
    db: Session = Depends(get_db),
):
    req = db.query(DemoRequest).filter(DemoRequest.id == demo_id).first()
    if not req:
        raise HTTPException(404, "Demo request not found")

    from app.config import settings
    if not settings.ANTHROPIC_API_KEY:
        raise HTTPException(501, "ANTHROPIC_API_KEY not configured")

    try:
        import anthropic
    except ImportError:
        raise HTTPException(501, "anthropic package not installed")

    _LABELS = {
        "vehicle_validation": "Vehicle Validation System",
        "traffic_studies": "Traffic Studies Platform",
        "analytics": "Analytics & Reporting",
        "full_suite": "Full TVVS Suite",
    }
    label = _LABELS.get(req.service_type, "TVVS Platform")

    client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
    msg = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=2048,
        messages=[{
            "role": "user",
            "content": (
                f"You are analysing a sales demo transcript for {label} "
                f"sold to {req.organization}.\n\n"
                "Extract the following and respond in strict JSON:\n\n"
                "{\n"
                '  "new_requirements": ["list of new features or customisations the client mentioned"],\n'
                '  "pain_points": ["key problems they want solved"],\n'
                '  "budget_signals": ["any pricing or budget discussions"],\n'
                '  "objections": ["concerns or hesitations raised"],\n'
                '  "next_steps": ["agreed follow-up actions"],\n'
                '  "upgrade_opportunities": ["upsell opportunities identified"],\n'
                '  "sentiment": "positive|neutral|negative",\n'
                '  "summary": "2-3 sentence executive summary"\n'
                "}\n\n"
                f"TRANSCRIPT:\n{data.transcript}"
            ),
        }],
    )

    import json
    raw = msg.content[0].text
    try:
        analysis = json.loads(raw)
    except json.JSONDecodeError:
        analysis = {"raw": raw}

    req.transcript = data.transcript
    req.ai_analysis = analysis
    req.status = DemoStatus.ANALYZED
    db.commit()

    return {"analysis": analysis, "status": "analyzed"}


# ── Google OAuth helpers ───────────────────────────────────────────────────────

@router.get("/google/status")
def google_status(current_user=Depends(require_role("admin"))):
    try:
        from app.modules.google_calendar import check_auth_status
        return check_auth_status()
    except ImportError:
        return {"connected": False, "reason": "google libraries not installed"}


@router.get("/google/callback")
def google_oauth_callback(code: str = None, error: str = None):
    """Google redirects here after the user approves — exchanges code for token."""
    if error:
        return RedirectResponse(url=f"/?google_error={error}")
    if not code:
        return RedirectResponse(url="/?google_error=no_code")
    try:
        from app.modules.google_calendar import exchange_auth_code
        exchange_auth_code(code)
        return RedirectResponse(url="/?google_connected=1")
    except Exception as e:
        return RedirectResponse(url=f"/?google_error={str(e)[:100]}")


@router.post("/google/auth-code")
def google_auth_code(body: dict, current_user=Depends(require_role("admin"))):
    code = body.get("code", "").strip()
    if not code:
        raise HTTPException(400, "code is required")
    try:
        from app.modules.google_calendar import exchange_auth_code
        return exchange_auth_code(code)
    except ImportError:
        raise HTTPException(501, "google libraries not installed")
