from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.db_models import ValidationCase
from app.config import settings


def check_duplicate(
    plate: str,
    country_code: str,
    db: Session,
    exclude_case_id: str = None,
) -> dict:
    """
    Check if a plate+country combination was already submitted within DEDUP_WINDOW_HOURS.
    Returns is_duplicate flag and the original case reference.
    """
    if not plate or len(plate.strip()) < 2:
        return {"is_duplicate": False, "duplicate_of": None, "duplicate_case_number": None}

    cutoff = datetime.utcnow() - timedelta(hours=settings.DEDUP_WINDOW_HOURS)

    q = (
        db.query(ValidationCase)
        .filter(
            ValidationCase.detected_plate == plate.upper().strip(),
            ValidationCase.country_code == (country_code or "").upper(),
            ValidationCase.created_at >= cutoff,
            ValidationCase.is_duplicate == False,
        )
    )
    if exclude_case_id:
        q = q.filter(ValidationCase.id != exclude_case_id)

    original = q.order_by(ValidationCase.created_at.asc()).first()

    if original:
        return {
            "is_duplicate": True,
            "duplicate_of": original.id,
            "duplicate_case_number": original.case_number,
        }
    return {"is_duplicate": False, "duplicate_of": None, "duplicate_case_number": None}
