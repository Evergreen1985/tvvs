from fastapi import APIRouter, Depends, HTTPException
from typing import Optional

from app.auth import get_current_user
from app.models.db_models import User
from app.config import settings
from app.modules.registry_client import registry_lookup

router = APIRouter(prefix="/api/registry", tags=["Registry"])


@router.get("/lookup")
def lookup_plate(
    plate: str,
    country_code: Optional[str] = None,
    current_user: User = Depends(get_current_user),
):
    if not plate or len(plate.strip()) < 2:
        raise HTTPException(400, "Plate number is required (min 2 chars)")
    result = registry_lookup(
        plate.strip(),
        country_code,
        dvla_api_key=settings.DVLA_API_KEY,
    )
    return result


@router.get("/sources")
def list_sources(current_user: User = Depends(get_current_user)):
    return {
        "sources": [
            {"country": "UK",  "name": "DVLA Vehicle Enquiry Service",
             "live": bool(settings.DVLA_API_KEY),
             "note": "Free API key at developer-portal.driver-vehicle-licensing.api.gov.uk"},
            {"country": "IND", "name": "VAHAN (National Register)", "live": False, "note": "Smart mock — requires gov credentials for live"},
            {"country": "USA", "name": "NMVTIS",                    "live": False, "note": "Smart mock — requires licensed data provider"},
            {"country": "DEU", "name": "Kraftfahrt-Bundesamt (KBA)", "live": False, "note": "Smart mock — no public API"},
            {"country": "UAE", "name": "RTA / MOI",                 "live": False, "note": "Smart mock — no public API"},
            {"country": "AUS", "name": "NEVDIS (National Exchange of Vehicle and Driver Information System)", "live": False,
             "note": "Smart mock — covers all 8 states/territories, PPSR encumbrance, CTP insurance, written-off status"},
        ]
    }
