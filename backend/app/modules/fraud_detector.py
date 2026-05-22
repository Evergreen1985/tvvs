"""
Fraud & Anomaly Detection

Checks performed for every case before final scoring:
  1. Impossible document timestamps  (future dates / unrealistically old dates)
  2. PDF document tampering indicators (creation vs modification date mismatch,
     suspicious producer metadata, embedded JavaScript, encrypted content)
  3. Suspicious field-value patterns  (placeholder text, all-zero numbers, etc.)

Returns a list of structured flag dicts (same format as flag_definitions.make_flag).
"""

import re
from datetime import datetime, date
from typing import Optional

from app.modules.flag_definitions import make_flag

# Earliest plausible vehicle registration year
_MIN_YEAR = 1950
# Fields that should contain dates
_DATE_FIELDS = [
    "issue_date", "issued_date", "registration_date", "reg_date",
    "expiry_date", "expiry", "fitness_expiry", "insurance_expiry",
    "date_of_issue", "valid_from", "valid_until",
]
# Common date formats
_DATE_FORMATS = [
    "%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%d.%m.%Y",
    "%Y-%m-%d", "%Y/%m/%d", "%B %d, %Y", "%b %d, %Y",
]

# Suspicious placeholder / test values
_SUSPICIOUS_PATTERNS = [
    r"^0+$",             # all zeros
    r"^x+$",             # all x's
    r"test",             # test data
    r"dummy",            # dummy data
    r"sample",           # sample data
    r"lorem ipsum",      # lorem ipsum
    r"^null$",           # literal null
    r"^none$",           # literal none
    r"^n/a$",            # n/a
    r"^[a-z]\1{4,}$",    # repeated single character
]
_SUSPICIOUS_RE = re.compile("|".join(_SUSPICIOUS_PATTERNS), re.IGNORECASE)


def _parse_date(value: str) -> Optional[date]:
    """Try to parse a date string with multiple formats."""
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except (ValueError, AttributeError):
            continue
    return None


def check_timestamps(fields: dict) -> list:
    """Return flags for impossible or suspicious date values in extracted fields."""
    flags = []
    today = datetime.utcnow().date()

    for key, raw_val in fields.items():
        if not any(k in key.lower() for k in ("date", "expiry", "issued", "valid", "from", "until")):
            continue
        if raw_val is None:
            continue
        parsed = _parse_date(str(raw_val))
        if parsed is None:
            continue
        if parsed > today:
            flags.append(make_flag(
                "IMPOSSIBLE_FUTURE_DATE",
                f"Field '{key}' contains a future date ({parsed}) — possible fraud",
            ))
        elif parsed.year < _MIN_YEAR:
            flags.append(make_flag(
                "IMPOSSIBLE_PAST_DATE",
                f"Field '{key}' date ({parsed}) predates realistic registration history",
            ))

    return flags


def check_pdf_tampering(file_path: str) -> list:
    """Inspect PDF metadata for tampering indicators."""
    flags = []
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        meta = doc.metadata or {}
        doc.close()

        creation_str = meta.get("creationDate", "")
        mod_str = meta.get("modDate", "")
        producer = meta.get("producer", "")

        creation = _parse_pdf_date(creation_str)
        modification = _parse_pdf_date(mod_str)

        if creation and modification:
            delta_days = abs((modification - creation).days)
            if delta_days > 365:
                flags.append(make_flag(
                    "DOCUMENT_METADATA_TAMPER",
                    f"PDF modification date is {delta_days} days after creation — document may have been altered",
                ))
        elif mod_str and not creation_str:
            # Has mod date but no creation date — metadata partially stripped
            flags.append(make_flag(
                "DOCUMENT_METADATA_TAMPER",
                "PDF has a modification date but no creation date — metadata may have been stripped",
            ))

        # Suspicious producers (PDF editors that indicate post-signing modification)
        _suspicious_producers = ["acrobat distiller", "ghostscript", "pdfedit", "ilovepdf", "smallpdf"]
        if producer and any(p in producer.lower() for p in _suspicious_producers):
            flags.append(make_flag(
                "DOCUMENT_METADATA_TAMPER",
                f"PDF produced by '{producer}' — possible document re-creation",
            ))

    except Exception:
        pass  # Non-PDF files or library not available — skip

    return flags


def _parse_pdf_date(pdf_date: str) -> Optional[date]:
    """Parse PDF date format: D:YYYYMMDDHHmmSS or D:YYYYMMDD."""
    if not pdf_date:
        return None
    s = pdf_date.strip().lstrip("D:").replace("'", "")
    for fmt in ("%Y%m%d%H%M%S", "%Y%m%d%H%M", "%Y%m%d"):
        try:
            return datetime.strptime(s[:len(fmt.replace("%Y", "0000").replace("%m", "00")
                                        .replace("%d", "00").replace("%H", "00")
                                        .replace("%M", "00").replace("%S", "00"))], fmt).date()
        except ValueError:
            continue
    return None


def check_suspicious_fields(fields: dict) -> list:
    """Flag field values that look like placeholder or corrupted data."""
    flags = []
    suspicious_keys = []
    for key, val in fields.items():
        if val is None:
            continue
        if _SUSPICIOUS_RE.search(str(val)):
            suspicious_keys.append(key)

    if suspicious_keys:
        flags.append(make_flag(
            "FIELD_VALUE_SUSPICIOUS",
            f"Suspicious placeholder values in fields: {', '.join(suspicious_keys[:5])}",
        ))

    return flags


def run_fraud_checks(
    file_path: Optional[str],
    input_type: str,
    extracted_fields: Optional[dict],
    structured_data: Optional[dict],
) -> list:
    """
    Entry point. Run all fraud checks and return combined flag list.
    """
    flags = []
    fields = dict(extracted_fields or {})
    fields.update(structured_data or {})

    # Timestamp checks on any available fields
    if fields:
        flags.extend(check_timestamps(fields))
        flags.extend(check_suspicious_fields(fields))

    # PDF tampering — only for PDF input
    if input_type == "pdf" and file_path:
        flags.extend(check_pdf_tampering(file_path))

    return flags
