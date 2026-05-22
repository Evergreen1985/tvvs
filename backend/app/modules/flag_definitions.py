"""
Centralised flag registry.  Every flag the system can emit is defined here with
a stable code, a severity level, and a human-readable message template.

Severity levels (lowest → highest impact):
  info     – informational, no score penalty
  warning  – moderate concern, soft penalty
  high     – significant concern, hard penalty
  critical – hard block: stolen / sanctions / INTERPOL / tampered document
"""

from typing import TypedDict

SEVERITY_LEVELS = ("info", "warning", "high", "critical")

# Each entry: code -> {severity, message}
FLAG_REGISTRY: dict[str, dict] = {
    # ── Layer 1: format ───────────────────────────────────────────────────────
    "NO_PLATE_DETECTED":              {"severity": "high",     "message": "No licence plate could be detected in this submission"},
    "COUNTRY_UNKNOWN":                {"severity": "warning",  "message": "Country code could not be determined; format check skipped"},
    "INVALID_PLATE_FORMAT":           {"severity": "warning",  "message": "Plate does not match the expected format for its country"},
    "EXPIRY_DATE_EXPIRED":            {"severity": "warning",  "message": "Document expiry date has passed"},
    "FITNESS_EXPIRY_EXPIRED":         {"severity": "warning",  "message": "Vehicle fitness certificate has expired"},
    "INSURANCE_EXPIRY_EXPIRED":       {"severity": "warning",  "message": "Insurance expiry date has passed"},
    # ── Layer 2: registry ─────────────────────────────────────────────────────
    "NO_PLATE_FOR_LOOKUP":            {"severity": "high",     "message": "Cannot perform registry lookup without a plate number"},
    "PLATE_NOT_IN_REGISTRY":          {"severity": "high",     "message": "Plate number was not found in the national vehicle registry"},
    "STOLEN_VEHICLE_ALERT":           {"severity": "critical", "message": "Vehicle has been reported as stolen in the national registry"},
    "REGISTRATION_EXPIRED_IN_REGISTRY": {"severity": "warning","message": "Registry shows registration has expired"},
    "SANCTIONS_HIT":                  {"severity": "critical", "message": "Vehicle owner matches a sanctions / OFAC list entry"},
    "INTERPOL_HIT":                   {"severity": "critical", "message": "Vehicle flagged in INTERPOL FINDS stolen-vehicle database"},
    "OWNER_SANCTIONS_HIT":            {"severity": "critical", "message": "Registered owner appears on OFAC/EU Consolidated sanctions list"},
    # ── Layer 3: consistency ──────────────────────────────────────────────────
    "PLATE_DOC_MISMATCH":             {"severity": "high",     "message": "Plate number from OCR does not match the plate in the document"},
    "MAKE_MISMATCH":                  {"severity": "warning",  "message": "Vehicle make detected visually differs from the document"},
    "COLOR_MISMATCH":                 {"severity": "info",     "message": "Vehicle colour detected visually differs from the document"},
    # ── Duplicate detection ───────────────────────────────────────────────────
    "DUPLICATE_RECORD":               {"severity": "warning",  "message": "This plate was already submitted within the last 24 hours"},
    # ── Fraud / anomaly detection ─────────────────────────────────────────────
    "IMPOSSIBLE_FUTURE_DATE":         {"severity": "high",     "message": "A document date is set in the future — possible fraud or data-entry error"},
    "IMPOSSIBLE_PAST_DATE":           {"severity": "warning",  "message": "A document date predates realistic vehicle registration history"},
    "DOCUMENT_METADATA_TAMPER":       {"severity": "critical", "message": "Document metadata shows signs of post-creation modification"},
    "DOCUMENT_CREATION_DATE_MISMATCH":{"severity": "high",     "message": "PDF creation date and stated document date are inconsistent"},
    "FIELD_VALUE_SUSPICIOUS":         {"severity": "warning",  "message": "One or more field values contain suspicious patterns"},
    "SPEED_IMPOSSIBILITY":            {"severity": "high",     "message": "Journey analysis indicates travel speed exceeds physical limits"},
}


def make_flag(code: str, override_message: str | None = None) -> dict:
    """Return a structured flag dict for the given code.

    Falls back gracefully if the code is not registered.
    """
    entry = FLAG_REGISTRY.get(code)
    if entry:
        return {
            "code": code,
            "severity": entry["severity"],
            "message": override_message or entry["message"],
        }
    # Unknown code — treat as warning
    return {
        "code": code,
        "severity": "warning",
        "message": override_message or f"Validation flag: {code}",
    }


def flag_code(flag) -> str:
    """Extract the code from either a structured flag dict or a legacy string."""
    if isinstance(flag, dict):
        return flag.get("code", "")
    return str(flag)


def flag_severity(flag) -> str:
    """Extract the severity from either a structured flag dict or a legacy string."""
    if isinstance(flag, dict):
        return flag.get("severity", "warning")
    # Legacy: ALL_CAPS_WITH_UNDERSCORE was treated as critical
    s = str(flag)
    if s.isupper() and "_" in s:
        return "critical"
    return "warning"


def is_critical(flag) -> bool:
    return flag_severity(flag) == "critical"


def flags_have_critical(flags: list) -> bool:
    return any(is_critical(f) for f in flags)
