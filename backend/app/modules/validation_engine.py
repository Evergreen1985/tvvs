import re
import random
from typing import Optional
from datetime import datetime
from app.modules.country_configs import (
    COUNTRY_CONFIGS, validate_plate_format, detect_country_from_plate
)
from app.modules.registry_client import registry_lookup
from app.modules.flag_definitions import make_flag, flags_have_critical


# ── Mock Registry Responses ──────────────────────────────────────────────────

def _mock_registry_lookup(plate: str, country_code: str) -> dict:
    """Simulate a national vehicle registry API call."""
    seed = hash(plate + country_code) % 10000
    random.seed(seed)

    hit = random.random() > 0.15  # 85% hit rate
    if not hit:
        return {"found": False, "reason": "Plate not found in registry"}

    stolen = random.random() < 0.03   # 3% stolen
    sanctions = random.random() < 0.02  # 2% sanctioned
    expired = random.random() < 0.10   # 10% expired

    return {
        "found": True,
        "stolen": stolen,
        "sanctions_match": sanctions,
        "registration_expired": expired,
        "owner_name": f"Registry Owner {seed % 999}",
        "registered_country": country_code,
        "last_updated": "2025-12-01",
        "vehicle_type": random.choice(["sedan", "suv", "truck", "van"]),
        "confidence": round(random.uniform(0.82, 0.99), 3),
    }


def _mock_interpol_check(plate: str, vin: Optional[str]) -> dict:
    seed = hash((plate or "") + (vin or "")) % 10000
    random.seed(seed + 42)
    hit = random.random() < 0.02  # 2% INTERPOL hit
    return {
        "checked": True,
        "hit": hit,
        "database": "INTERPOL FINDS (mock)",
        "hit_type": "stolen_vehicle" if hit else None,
    }


def _mock_sanctions_check(owner_name: Optional[str]) -> dict:
    if not owner_name:
        return {"checked": False, "reason": "No owner name provided"}
    seed = hash(owner_name) % 10000
    random.seed(seed + 99)
    hit = random.random() < 0.01  # 1% sanctions hit
    return {
        "checked": True,
        "hit": hit,
        "list": "OFAC/EU Consolidated (mock)" if hit else None,
    }


# ── Layer 1: Format Validation ───────────────────────────────────────────────

def layer1_format_validation(
    plate: Optional[str],
    country_code: Optional[str],
    extracted_fields: Optional[dict],
) -> dict:
    result = {"passed": True, "score": 1.0, "flags": [], "details": {}}

    if not plate:
        result["flags"].append(make_flag("NO_PLATE_DETECTED"))
        result["score"] = 0.1
        result["passed"] = False
        return result

    if not country_code:
        detected = detect_country_from_plate(plate)
        if detected:
            country_code = detected
            result["details"]["auto_detected_country"] = detected
        else:
            result["flags"].append(make_flag("COUNTRY_UNKNOWN"))
            result["score"] = 0.4

    if country_code:
        fmt = validate_plate_format(plate, country_code)
        result["details"]["format_check"] = fmt
        if not fmt["valid"]:
            result["flags"].append(make_flag("INVALID_PLATE_FORMAT"))
            result["score"] *= fmt["score"]
            result["passed"] = False
        else:
            result["score"] *= fmt["score"]

    # Date checks
    if extracted_fields:
        _date_flag_map = {
            "expiry_date":       "EXPIRY_DATE_EXPIRED",
            "expiry":            "EXPIRY_DATE_EXPIRED",
            "fitness_expiry":    "FITNESS_EXPIRY_EXPIRED",
            "insurance_expiry":  "INSURANCE_EXPIRY_EXPIRED",
        }
        for date_key, flag_code in _date_flag_map.items():
            if date_key in extracted_fields:
                date_str = str(extracted_fields[date_key])
                try:
                    for fmt_str in ["%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d"]:
                        try:
                            dt = datetime.strptime(date_str, fmt_str)
                            if dt < datetime.now():
                                result["flags"].append(make_flag(flag_code))
                                result["score"] *= 0.5
                            break
                        except ValueError:
                            continue
                except Exception:
                    pass

    return result


# ── Layer 2: Cross-Reference Validation ─────────────────────────────────────

def layer2_cross_reference(
    plate: Optional[str],
    country_code: Optional[str],
    vin: Optional[str],
    owner_name: Optional[str],
) -> dict:
    result = {"passed": True, "score": 1.0, "flags": [], "details": {}}

    if not plate:
        result["passed"] = False
        result["score"] = 0.1
        result["flags"].append(make_flag("NO_PLATE_FOR_LOOKUP"))
        return result

    from app.config import settings
    dvla_key = getattr(settings, "DVLA_API_KEY", "")
    registry = registry_lookup(plate, country_code or "USA", dvla_api_key=dvla_key)
    # Strip PII fields from stored details
    result["details"]["registry"] = {k: v for k, v in registry.items() if k not in ("owner_name",)}

    if not registry["found"]:
        result["flags"].append(make_flag("PLATE_NOT_IN_REGISTRY"))
        result["score"] *= 0.3
        result["passed"] = False
    else:
        result["score"] *= registry["confidence"]
        if registry.get("stolen"):
            result["flags"].append(make_flag("STOLEN_VEHICLE_ALERT"))
            result["score"] = 0.0
            result["passed"] = False
        if registry.get("registration_expired"):
            result["flags"].append(make_flag("REGISTRATION_EXPIRED_IN_REGISTRY"))
            result["score"] *= 0.6
        if registry.get("sanctions_match"):
            result["flags"].append(make_flag("SANCTIONS_HIT"))
            result["score"] = 0.0
            result["passed"] = False

    config = COUNTRY_CONFIGS.get(country_code or "USA", {})

    if config.get("interpol_check"):
        interpol = _mock_interpol_check(plate, vin)
        result["details"]["interpol"] = interpol
        if interpol.get("hit"):
            result["flags"].append(make_flag("INTERPOL_HIT"))
            result["score"] = 0.0
            result["passed"] = False

    if config.get("sanctions_check") and owner_name:
        sanctions = _mock_sanctions_check(owner_name)
        result["details"]["sanctions"] = sanctions
        if sanctions.get("hit"):
            result["flags"].append(make_flag("OWNER_SANCTIONS_HIT"))
            result["score"] = 0.0
            result["passed"] = False

    return result


# ── Layer 3: Consistency Validation ──────────────────────────────────────────

def layer3_consistency(
    plate: Optional[str],
    extracted_fields: Optional[dict],
    detected_make: Optional[str],
    detected_color: Optional[str],
    country_code: Optional[str],
) -> dict:
    result = {"passed": True, "score": 0.8, "flags": [], "details": {}}

    if not extracted_fields:
        result["details"]["note"] = "No document fields to cross-check"
        return result

    # Check plate consistency
    doc_plate = extracted_fields.get("plate_number", extracted_fields.get("reg_no", ""))
    if doc_plate and plate:
        doc_clean = re.sub(r"[\s\-]", "", doc_plate).upper()
        ocr_clean = re.sub(r"[\s\-]", "", plate).upper()
        if doc_clean == ocr_clean:
            result["score"] = min(1.0, result["score"] + 0.2)
            result["details"]["plate_match"] = "exact"
        elif doc_clean[:4] == ocr_clean[:4]:
            result["details"]["plate_match"] = "partial"
        else:
            result["flags"].append(make_flag("PLATE_DOC_MISMATCH"))
            result["score"] *= 0.4
            result["passed"] = False
            result["details"]["plate_match"] = "mismatch"

    # Check make consistency
    doc_make = extracted_fields.get("vehicle_make", "")
    if doc_make and detected_make:
        if doc_make.lower() in detected_make.lower() or detected_make.lower() in doc_make.lower():
            result["score"] = min(1.0, result["score"] + 0.1)
            result["details"]["make_match"] = True
        else:
            result["flags"].append(make_flag("MAKE_MISMATCH"))
            result["score"] *= 0.7

    # Check color consistency
    doc_color = extracted_fields.get("vehicle_color", extracted_fields.get("color", ""))
    if doc_color and detected_color:
        if doc_color.lower() in detected_color.lower() or detected_color.lower() in doc_color.lower():
            result["score"] = min(1.0, result["score"] + 0.05)
        else:
            result["flags"].append(make_flag("COLOR_MISMATCH"))
            result["score"] *= 0.85

    return result


# ── Master Validation Runner ──────────────────────────────────────────────────

def run_full_validation(
    plate: Optional[str],
    country_code: Optional[str],
    extracted_fields: Optional[dict],
    vin: Optional[str] = None,
    owner_name: Optional[str] = None,
    detected_make: Optional[str] = None,
    detected_color: Optional[str] = None,
) -> dict:
    l1 = layer1_format_validation(plate, country_code, extracted_fields)
    l2 = layer2_cross_reference(plate, country_code, vin, owner_name)
    l3 = layer3_consistency(plate, extracted_fields, detected_make, detected_color, country_code)

    all_flags = l1["flags"] + l2["flags"] + l3["flags"]
    critical_flags = [f for f in all_flags if flags_have_critical([f])]

    overall_passed = l1["passed"] and l2["passed"] and l3["passed"]
    composite_score = (l1["score"] * 0.30) + (l2["score"] * 0.45) + (l3["score"] * 0.25)

    return {
        "layer1": l1,
        "layer2": l2,
        "layer3": l3,
        "all_flags": all_flags,
        "critical_flags": critical_flags,
        "overall_passed": overall_passed,
        "composite_score": round(composite_score, 3),
        "has_critical_alert": len(critical_flags) > 0,
    }
