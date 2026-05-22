"""Journey feasibility and return-trip detection for ANPR OD studies."""
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.db_models import ANPRCapture, LocationRoute


def _find_route(origin: str, destination: str, routes: list) -> LocationRoute | None:
    o = origin.upper().strip()
    d = destination.upper().strip()
    for r in routes:
        ro = r.origin.upper().strip()
        rd = r.destination.upper().strip()
        if (ro == o and rd == d) or (ro == d and rd == o):
            return r
    # Partial substring match for long site names
    for r in routes:
        ro = r.origin.upper().strip()
        rd = r.destination.upper().strip()
        if (ro in o or o in ro) and (rd in d or d in rd):
            return r
        if (ro in d or d in ro) and (rd in o or o in rd):
            return r
    return None


def _check_feasibility(origin: str, destination: str, elapsed_seconds: int, routes: list) -> dict | None:
    if elapsed_seconds <= 0:
        return None
    route = _find_route(origin, destination, routes)
    if route is None:
        if elapsed_seconds < 30:
            return {
                "type": "EXTREME_JOURNEY_TIME",
                "reason": f"Journey from '{origin}' to '{destination}' in {elapsed_seconds}s — physically implausible",
                "elapsed_seconds": elapsed_seconds,
                "implied_speed_kmh": None,
                "max_realistic_kmh": None,
                "distance_km": None,
            }
        return None
    implied_speed = route.distance_km / (elapsed_seconds / 3600.0)
    if implied_speed > route.max_realistic_kmh:
        return {
            "type": "IMPOSSIBLE_SPEED",
            "reason": (
                f"{origin} → {destination} ({route.distance_km} km) in {elapsed_seconds}s "
                f"implies {implied_speed:.0f} km/h — exceeds max {route.max_realistic_kmh} km/h"
            ),
            "elapsed_seconds": elapsed_seconds,
            "implied_speed_kmh": round(implied_speed, 1),
            "max_realistic_kmh": route.max_realistic_kmh,
            "distance_km": route.distance_km,
        }
    return None


def analyze_study_journeys(study_id: str, db: Session, max_findings: int = 100) -> list[dict]:
    """
    Analyze all ANPR captures in a study for:
    - Impossible journey speeds (distance / time > max_realistic_kmh)
    - Return trips (same plate, same site, opposite direction, within 30 min)
    Returns up to max_findings anomalies sorted by severity.
    """
    records = db.query(ANPRCapture).filter(ANPRCapture.study_id == study_id).all()
    routes = db.query(LocationRoute).all()
    findings: list[dict] = []

    # ── Feasibility checks on matched journeys ───────────────────────────────
    for r in records:
        if r.matched_site and r.journey_time_s:
            anomaly = _check_feasibility(
                origin=r.site_name or r.site_id,
                destination=r.matched_site,
                elapsed_seconds=r.journey_time_s,
                routes=routes,
            )
            if anomaly:
                findings.append({
                    "capture_id": r.id,
                    "image_url": f"/api/journey/capture-image/{r.id}",
                    "plate": r.plate_number,
                    "origin": r.site_name or r.site_id,
                    "destination": r.matched_site,
                    "captured_at": r.captured_at,
                    **anomaly,
                })
            if len(findings) >= max_findings:
                break

    # ── Return-trip detection (in-memory index) ──────────────────────────────
    if len(findings) < max_findings:
        site_index: dict[tuple, list[str]] = {}
        for r in records:
            if r.direction and r.site_name:
                key = (r.plate_number, r.site_name, r.direction)
                site_index.setdefault(key, []).append(r.captured_at)

        window_s = 30 * 60
        seen_return: set = set()

        for r in records:
            if not (r.direction and r.site_name):
                continue
            opposite = "outbound" if r.direction == "inbound" else "inbound"
            opp_key = (r.plate_number, r.site_name, opposite)
            if opp_key not in site_index:
                continue
            try:
                t1 = datetime.fromisoformat(r.captured_at)
            except Exception:
                continue
            for t2_str in site_index[opp_key]:
                try:
                    t2 = datetime.fromisoformat(t2_str)
                    gap = abs((t1 - t2).total_seconds())
                    if gap <= window_s:
                        dedup = (r.plate_number, r.site_name, min(r.captured_at, t2_str))
                        if dedup not in seen_return:
                            seen_return.add(dedup)
                            findings.append({
                                "capture_id": r.id,
                                "image_url": f"/api/journey/capture-image/{r.id}",
                                "plate": r.plate_number,
                                "origin": r.site_name,
                                "destination": r.site_name,
                                "captured_at": r.captured_at,
                                "type": "RETURN_TRIP",
                                "reason": (
                                    f"Plate {r.plate_number} at {r.site_name}: "
                                    f"{r.direction} then {opposite} within 30 min (gap {int(gap)}s)"
                                ),
                                "elapsed_seconds": int(gap),
                                "implied_speed_kmh": None,
                                "max_realistic_kmh": None,
                                "distance_km": None,
                            })
                            if len(findings) >= max_findings:
                                break
                except Exception:
                    continue
            if len(findings) >= max_findings:
                break

    findings.sort(key=lambda x: (0 if x["type"] == "IMPOSSIBLE_SPEED" else 1, x.get("captured_at", "")))
    return findings
