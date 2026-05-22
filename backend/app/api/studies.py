from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional

from app.database import get_db
from app.auth import get_current_user
from app.models.db_models import (
    TrafficStudy, TMCRecord, QueueRecord,
    PedestrianRecord, ANPRCapture, ParkingObservation, User
)
from app.modules.journey_analyzer import analyze_study_journeys

router = APIRouter(prefix="/api/studies", tags=["Traffic Studies"])


# ── Studies list / detail ────────────────────────────────────────────────────

@router.get("/")
def list_studies(
    study_type: Optional[str] = None,
    country_code: Optional[str] = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(TrafficStudy)
    if study_type:
        q = q.filter(TrafficStudy.study_type == study_type)
    if country_code:
        q = q.filter(TrafficStudy.country_code == country_code.upper())
    studies = q.order_by(TrafficStudy.survey_date.desc()).all()
    return [_study_dict(s, db) for s in studies]


@router.get("/{study_id}")
def get_study(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    s = db.query(TrafficStudy).filter(TrafficStudy.id == study_id).first()
    if not s:
        raise HTTPException(404, "Study not found")
    return _study_dict(s, db)


def _study_dict(s: TrafficStudy, db: Session) -> dict:
    record_count = _record_count(s, db)
    return {
        "id": s.id, "study_type": s.study_type, "study_ref": s.study_ref,
        "site_name": s.site_name, "location": s.location, "city": s.city,
        "country_code": s.country_code, "survey_date": s.survey_date,
        "survey_end": s.survey_end, "client": s.client,
        "status": s.status, "notes": s.notes,
        "created_at": s.created_at.isoformat() if s.created_at else None,
        "record_count": record_count,
    }


def _record_count(s: TrafficStudy, db: Session) -> int:
    table_map = {
        "tmc": TMCRecord, "queue": QueueRecord,
        "pedestrian": PedestrianRecord, "anpr_od": ANPRCapture, "parking": ParkingObservation,
    }
    model = table_map.get(s.study_type)
    if not model:
        return 0
    return db.query(func.count(model.id)).filter(model.study_id == s.id).scalar() or 0


# ── TMC ──────────────────────────────────────────────────────────────────────

@router.get("/{study_id}/tmc")
def get_tmc(study_id: str, approach: Optional[str] = None, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    q = db.query(TMCRecord).filter(TMCRecord.study_id == study_id)
    if approach:
        q = q.filter(TMCRecord.approach == approach)
    return [r.__dict__ for r in q.order_by(TMCRecord.interval_start).all()]


@router.get("/{study_id}/tmc/summary")
def tmc_summary(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    records = db.query(TMCRecord).filter(TMCRecord.study_id == study_id).all()
    totals_by_class = {}
    totals_by_approach = {}
    totals_by_movement = {}
    grand_total = 0
    for r in records:
        totals_by_class[r.vehicle_class] = totals_by_class.get(r.vehicle_class, 0) + r.count
        totals_by_approach[r.approach]   = totals_by_approach.get(r.approach, 0) + r.count
        totals_by_movement[r.movement]   = totals_by_movement.get(r.movement, 0) + r.count
        grand_total += r.count
    return {
        "grand_total": grand_total,
        "by_vehicle_class": totals_by_class,
        "by_approach": totals_by_approach,
        "by_movement": totals_by_movement,
        "intervals": sorted({r.interval_start for r in records}),
    }


# ── Queue ────────────────────────────────────────────────────────────────────

@router.get("/{study_id}/queue")
def get_queue(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    records = db.query(QueueRecord).filter(QueueRecord.study_id == study_id).order_by(QueueRecord.interval_start).all()
    return [r.__dict__ for r in records]


@router.get("/{study_id}/queue/summary")
def queue_summary(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    records = db.query(QueueRecord).filter(QueueRecord.study_id == study_id).all()
    by_approach = {}
    for r in records:
        if r.approach not in by_approach:
            by_approach[r.approach] = {"max_queue_m": 0, "readings": [], "max_vehicles": 0}
        by_approach[r.approach]["max_queue_m"] = max(by_approach[r.approach]["max_queue_m"], r.max_queue_m or 0)
        by_approach[r.approach]["max_vehicles"] = max(by_approach[r.approach]["max_vehicles"], r.max_vehicles or 0)
        by_approach[r.approach]["readings"].append(r.avg_queue_m or 0)
    summary = {}
    for ap, d in by_approach.items():
        readings = d["readings"]
        summary[ap] = {
            "max_queue_m": round(d["max_queue_m"], 1),
            "avg_queue_m": round(sum(readings) / len(readings), 1) if readings else 0,
            "max_vehicles": d["max_vehicles"],
        }
    return {"by_approach": summary, "total_intervals": len({r.interval_start for r in records})}


# ── Pedestrian ───────────────────────────────────────────────────────────────

@router.get("/{study_id}/pedestrian")
def get_pedestrian(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    records = db.query(PedestrianRecord).filter(PedestrianRecord.study_id == study_id).order_by(PedestrianRecord.interval_start).all()
    return [r.__dict__ for r in records]


@router.get("/{study_id}/pedestrian/summary")
def pedestrian_summary(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    records = db.query(PedestrianRecord).filter(PedestrianRecord.study_id == study_id).all()
    total_ped = sum(r.pedestrian_count for r in records)
    total_cyc = sum(r.cyclist_count for r in records)
    by_crossing = {}
    for r in records:
        cp = r.crossing_point
        if cp not in by_crossing:
            by_crossing[cp] = {"pedestrians": 0, "cyclists": 0}
        by_crossing[cp]["pedestrians"] += r.pedestrian_count
        by_crossing[cp]["cyclists"]    += r.cyclist_count
    peak_interval = None
    peak_count = 0
    by_interval = {}
    for r in records:
        by_interval[r.interval_start] = by_interval.get(r.interval_start, 0) + r.pedestrian_count + r.cyclist_count
    if by_interval:
        peak_interval = max(by_interval, key=by_interval.get)
        peak_count = by_interval[peak_interval]
    return {
        "total_pedestrians": total_ped, "total_cyclists": total_cyc,
        "total_active_users": total_ped + total_cyc,
        "by_crossing": by_crossing,
        "peak_interval": peak_interval, "peak_count": peak_count,
    }


# ── ANPR OD ──────────────────────────────────────────────────────────────────

@router.get("/{study_id}/anpr_od")
def get_anpr(
    study_id: str,
    site_id: Optional[str] = None,
    limit: int = Query(200, le=1000),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(ANPRCapture).filter(ANPRCapture.study_id == study_id)
    if site_id:
        q = q.filter(ANPRCapture.site_id == site_id)
    records = q.order_by(ANPRCapture.captured_at).limit(limit).all()
    return [r.__dict__ for r in records]


@router.get("/{study_id}/anpr_od/summary")
def anpr_summary(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    records = db.query(ANPRCapture).filter(ANPRCapture.study_id == study_id).all()
    total_captures = len(records)
    matched = [r for r in records if r.matched_site]
    match_rate = round(len(matched) / total_captures * 100, 1) if total_captures else 0

    by_site = {}
    for r in records:
        sn = r.site_name or r.site_id
        if sn not in by_site:
            by_site[sn] = {"captures": 0, "matched": 0}
        by_site[sn]["captures"] += 1
        if r.matched_site:
            by_site[sn]["matched"] += 1

    by_class = {}
    for r in records:
        vc = r.vehicle_class or "unknown"
        by_class[vc] = by_class.get(vc, 0) + 1

    journey_times = [r.journey_time_s for r in matched if r.journey_time_s]
    avg_jt = round(sum(journey_times) / len(journey_times)) if journey_times else None
    min_jt = min(journey_times) if journey_times else None
    max_jt = max(journey_times) if journey_times else None

    od_matrix = {}
    for r in matched:
        origin = r.site_name or r.site_id
        dest   = r.matched_site
        key    = f"{origin} → {dest}"
        od_matrix[key] = od_matrix.get(key, 0) + 1

    suspicious = analyze_study_journeys(study_id, db, max_findings=20)
    impossible_speed = [f for f in suspicious if f["type"] == "IMPOSSIBLE_SPEED"]
    return_trips = [f for f in suspicious if f["type"] == "RETURN_TRIP"]

    return {
        "total_captures": total_captures, "total_matched": len(matched),
        "match_rate_pct": match_rate,
        "by_site": by_site, "by_vehicle_class": by_class,
        "od_matrix": dict(sorted(od_matrix.items(), key=lambda x: -x[1])[:10]),
        "journey_time": {
            "avg_seconds": avg_jt, "min_seconds": min_jt, "max_seconds": max_jt,
            "avg_minutes": round(avg_jt / 60, 1) if avg_jt else None,
        },
        "suspicious_journey_count": len(suspicious),
        "impossible_speed_count": len(impossible_speed),
        "return_trip_count": len(return_trips),
        "top_suspicious": suspicious[:5],
    }


# ── Parking ──────────────────────────────────────────────────────────────────

@router.get("/{study_id}/parking")
def get_parking(
    study_id: str,
    bay_zone: Optional[str] = None,
    limit: int = Query(500, le=2000),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    q = db.query(ParkingObservation).filter(ParkingObservation.study_id == study_id)
    if bay_zone:
        q = q.filter(ParkingObservation.bay_zone == bay_zone)
    records = q.order_by(ParkingObservation.observed_at).limit(limit).all()
    return [r.__dict__ for r in records]


@router.get("/{study_id}/parking/summary")
def parking_summary(study_id: str, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    records = db.query(ParkingObservation).filter(ParkingObservation.study_id == study_id).all()
    total = len(records)
    occupied = [r for r in records if r.is_occupied]
    non_compliant = [r for r in occupied if not r.is_compliant]

    occupancy_rate = round(len(occupied) / total * 100, 1) if total else 0
    compliance_rate = round((len(occupied) - len(non_compliant)) / len(occupied) * 100, 1) if occupied else 100

    durations = [r.duration_minutes for r in occupied if r.duration_minutes]
    avg_dur = round(sum(durations) / len(durations), 1) if durations else None

    by_zone = {}
    for r in records:
        z = r.bay_zone or "Unknown"
        if z not in by_zone:
            by_zone[z] = {"total": 0, "occupied": 0, "non_compliant": 0}
        by_zone[z]["total"] += 1
        if r.is_occupied:
            by_zone[z]["occupied"] += 1
        if r.is_occupied and not r.is_compliant:
            by_zone[z]["non_compliant"] += 1

    by_type = {}
    for r in records:
        st = r.space_type
        if st not in by_type:
            by_type[st] = {"total": 0, "occupied": 0}
        by_type[st]["total"] += 1
        if r.is_occupied:
            by_type[st]["occupied"] += 1

    # Occupancy over time (hourly average)
    by_hour = {}
    for r in records:
        hour = r.observed_at[11:13] if r.observed_at else "00"
        if hour not in by_hour:
            by_hour[hour] = {"total": 0, "occupied": 0}
        by_hour[hour]["total"] += 1
        if r.is_occupied:
            by_hour[hour]["occupied"] += 1

    hourly = {h: round(v["occupied"] / v["total"] * 100, 1) for h, v in sorted(by_hour.items()) if v["total"]}

    return {
        "total_observations": total, "total_spaces": len({r.space_id for r in records}),
        "avg_occupancy_rate_pct": occupancy_rate,
        "compliance_rate_pct": compliance_rate,
        "non_compliant_count": len(non_compliant),
        "avg_duration_minutes": avg_dur,
        "by_zone": {z: {**d, "occupancy_pct": round(d["occupied"]/d["total"]*100,1) if d["total"] else 0}
                    for z, d in by_zone.items()},
        "by_space_type": by_type,
        "hourly_occupancy_pct": hourly,
    }
