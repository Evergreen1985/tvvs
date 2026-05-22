import io
import os
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel
from PIL import Image, ImageDraw, ImageFont

from app.config import settings
from app.database import get_db
from app.auth import get_current_user
from app.models.db_models import ANPRCapture, LocationRoute, TrafficStudy, StudyType, User, gen_uuid
from app.modules.journey_analyzer import analyze_study_journeys

router = APIRouter(prefix="/api/journey", tags=["Journey Analysis"])

_ANPR_IMG_DIR = os.path.join(settings.UPLOAD_DIR, "anpr_captures")


class RouteCreate(BaseModel):
    origin: str
    destination: str
    distance_km: float
    speed_limit_kmh: Optional[int] = None
    max_realistic_kmh: int
    country_code: Optional[str] = None
    corridor_type: Optional[str] = None  # urban | highway | rural


@router.get("/routes")
def list_routes(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    routes = db.query(LocationRoute).order_by(LocationRoute.country_code, LocationRoute.origin).all()
    return [_route_dict(r) for r in routes]


@router.post("/routes", status_code=201)
def create_route(
    data: RouteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(403, "Admin only")
    route = LocationRoute(
        id=gen_uuid(),
        origin=data.origin.strip(),
        destination=data.destination.strip(),
        distance_km=data.distance_km,
        speed_limit_kmh=data.speed_limit_kmh,
        max_realistic_kmh=data.max_realistic_kmh,
        country_code=data.country_code.upper() if data.country_code else None,
        corridor_type=data.corridor_type,
    )
    db.add(route)
    db.commit()
    db.refresh(route)
    return _route_dict(route)


@router.delete("/routes/{route_id}", status_code=204)
def delete_route(
    route_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role != "admin":
        raise HTTPException(403, "Admin only")
    route = db.query(LocationRoute).filter(LocationRoute.id == route_id).first()
    if not route:
        raise HTTPException(404, "Route not found")
    db.delete(route)
    db.commit()


@router.get("/suspicious")
def suspicious_journeys(
    study_id: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    if study_id:
        studies = db.query(TrafficStudy).filter(TrafficStudy.id == study_id).all()
    else:
        studies = db.query(TrafficStudy).filter(
            TrafficStudy.study_type == StudyType.ANPR_OD
        ).all()

    all_findings: list[dict] = []
    for study in studies:
        findings = analyze_study_journeys(study.id, db, max_findings=50)
        for f in findings:
            all_findings.append({
                **f,
                "study_id": study.id,
                "study_ref": study.study_ref,
                "study_name": study.site_name,
                "country_code": study.country_code,
            })

    all_findings.sort(
        key=lambda x: (0 if x.get("type") == "IMPOSSIBLE_SPEED" else 1, x.get("captured_at", ""))
    )
    return {"total": len(all_findings), "findings": all_findings[:200]}


@router.get("/capture-image/{capture_id}")
def capture_image(
    capture_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    """Return the vehicle image for an ANPR capture.
    If a real image was stored, serve it. Otherwise generate a
    realistic-looking ANPR placeholder and cache it to disk."""
    capture = db.query(ANPRCapture).filter(ANPRCapture.id == capture_id).first()
    if not capture:
        raise HTTPException(404, "Capture not found")

    # Serve real image if stored
    if capture.image_path and os.path.isfile(capture.image_path):
        mt = "image/jpeg" if capture.image_path.endswith(".jpg") else "image/png"
        return FileResponse(capture.image_path, media_type=mt)

    # Check cached generated placeholder
    os.makedirs(_ANPR_IMG_DIR, exist_ok=True)
    cached = os.path.join(_ANPR_IMG_DIR, f"{capture_id}.jpg")
    if os.path.isfile(cached):
        return FileResponse(cached, media_type="image/jpeg")

    # Generate ANPR-style placeholder using Pillow
    img = _generate_anpr_image(
        plate=capture.plate_number,
        vehicle_class=capture.vehicle_class or "vehicle",
        site_name=capture.site_name or capture.site_id,
        captured_at=capture.captured_at,
        direction=capture.direction or "",
        speed_kmh=capture.speed_kmh,
    )
    img.save(cached, "JPEG", quality=85)

    # Update DB so future calls skip generation
    capture.image_path = cached
    db.commit()

    return FileResponse(cached, media_type="image/jpeg")


def _generate_anpr_image(
    plate: str,
    vehicle_class: str,
    site_name: str,
    captured_at: str,
    direction: str,
    speed_kmh,
) -> Image.Image:
    """Generate a dark-theme ANPR camera still with plate overlay."""
    W, H = 640, 400
    img = Image.new("RGB", (W, H), (18, 18, 20))
    draw = ImageDraw.Draw(img)

    # ── Gradient scanlines (simulate CCD noise) ─────────────────────────────
    for y in range(0, H, 4):
        alpha = int(6 * (y / H))
        draw.line([(0, y), (W, y)], fill=(alpha, alpha, alpha + 2))

    # ── Road/tarmac background strip ────────────────────────────────────────
    draw.rectangle([(0, H // 2 - 30), (W, H)], fill=(30, 30, 32))
    draw.rectangle([(0, H // 2 - 30), (W, H // 2 - 28)], fill=(80, 80, 80))  # kerb line

    # ── Lane marking dashes ──────────────────────────────────────────────────
    for x in range(0, W, 60):
        draw.rectangle([(x, H // 2 + 50), (x + 35, H // 2 + 55)], fill=(200, 180, 40))

    # ── Vehicle silhouette (simple box car) ─────────────────────────────────
    vx1, vy1, vx2, vy2 = 160, H // 2 - 100, 480, H // 2 + 20
    # Body
    draw.rectangle([(vx1, vy1 + 40), (vx2, vy2)], fill=(45, 45, 55))
    # Roof
    draw.polygon([
        (vx1 + 60, vy1 + 40), (vx1 + 100, vy1),
        (vx2 - 100, vy1), (vx2 - 60, vy1 + 40)
    ], fill=(38, 38, 48))
    # Windows
    draw.rectangle([(vx1 + 70, vy1 + 6), (vx1 + 150, vy1 + 38)], fill=(100, 160, 200, 120))
    draw.rectangle([(vx1 + 160, vy1 + 6), (vx2 - 70, vy1 + 38)], fill=(100, 160, 200, 120))
    # Wheels
    for wx in [vx1 + 60, vx2 - 60]:
        draw.ellipse([(wx - 28, vy2 - 28), (wx + 28, vy2 + 28)], fill=(20, 20, 20), outline=(80, 80, 80), width=6)
        draw.ellipse([(wx - 14, vy2 - 14), (wx + 14, vy2 + 14)], fill=(50, 50, 50))
    # Headlight glow (IR effect)
    draw.ellipse([(vx2 - 28, vy2 - 28), (vx2 + 2, vy2 - 4)], fill=(230, 230, 180))

    # ── Infrared timestamp overlay (top-left) ────────────────────────────────
    ts_text = captured_at[:19].replace("T", "  ")
    _draw_text_with_bg(draw, ts_text, (8, 8), font_size=14, fg=(200, 255, 200), bg=(0, 0, 0, 160))
    _draw_text_with_bg(draw, f"CAM-ANPR  {direction.upper()}", (8, 28), font_size=12, fg=(160, 220, 255), bg=(0, 0, 0, 160))
    _draw_text_with_bg(draw, site_name[:40], (8, 46), font_size=11, fg=(220, 220, 220), bg=(0, 0, 0, 160))

    # ── Speed overlay (top-right) ─────────────────────────────────────────────
    if speed_kmh:
        spd = f"{speed_kmh:.0f} km/h"
        _draw_text_with_bg(draw, spd, (W - 95, 8), font_size=15, fg=(255, 220, 80), bg=(0, 0, 0, 160))

    # ── Plate box ────────────────────────────────────────────────────────────
    px, py = W // 2 - 110, vy2 - 14
    draw.rectangle([(px - 4, py - 4), (px + 224, py + 36)], fill=(240, 220, 30), outline=(200, 180, 10), width=2)
    _draw_text_with_bg(draw, plate, (px + 2, py), font_size=26, fg=(10, 10, 10), bg=None, bold=True)

    # ── Vehicle class badge (bottom-left) ────────────────────────────────────
    _draw_text_with_bg(draw, f"CLASS: {vehicle_class.upper()}", (8, H - 22), font_size=12, fg=(255, 255, 255), bg=(0, 80, 180, 200))

    # ── Red ANPR watermark ───────────────────────────────────────────────────
    _draw_text_with_bg(draw, "ANPR CAPTURE  •  TVVS", (W // 2 - 90, H - 22), font_size=11, fg=(255, 80, 80), bg=None)

    return img


def _draw_text_with_bg(draw, text, pos, font_size=14, fg=(255, 255, 255), bg=None, bold=False):
    try:
        font = ImageFont.truetype("arial.ttf", font_size)
    except Exception:
        font = ImageFont.load_default()
    if bg is not None:
        bbox = draw.textbbox(pos, text, font=font)
        pad = 2
        draw.rectangle(
            [(bbox[0] - pad, bbox[1] - pad), (bbox[2] + pad, bbox[3] + pad)],
            fill=bg[:3] if len(bg) == 4 else bg,
        )
    draw.text(pos, text, fill=fg, font=font)


def _route_dict(r: LocationRoute) -> dict:
    return {
        "id": r.id,
        "origin": r.origin,
        "destination": r.destination,
        "distance_km": r.distance_km,
        "speed_limit_kmh": r.speed_limit_kmh,
        "max_realistic_kmh": r.max_realistic_kmh,
        "country_code": r.country_code,
        "corridor_type": r.corridor_type,
        "created_at": r.created_at.isoformat() if r.created_at else None,
    }
