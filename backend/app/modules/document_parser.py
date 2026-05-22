import os
import re
import json
from typing import Optional
from datetime import datetime


def _extract_pdf_text(file_path: str) -> str:
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(file_path)
        text = ""
        for page in doc:
            text += page.get_text()
        doc.close()
        return text
    except Exception as e:
        return f"PDF_ERROR: {str(e)}"


def _extract_fields_from_text(text: str, country_code: Optional[str]) -> dict:
    fields = {}
    patterns = {
        "plate_number": [
            r"(?:plate|registration|reg\.?)\s*(?:no\.?|number|#)?\s*:?\s*([A-Z0-9\s\-]{3,12})",
            r"(?:vehicle|license)\s+plate\s*:?\s*([A-Z0-9\s\-]{3,12})",
        ],
        "vin": [
            r"VIN\s*:?\s*([A-HJ-NPR-Z0-9]{17})",
            r"chassis\s*(?:no\.?|number)?\s*:?\s*([A-HJ-NPR-Z0-9]{17})",
        ],
        "owner_name": [
            r"(?:owner|registered\s+to|name)\s*:?\s*([A-Za-z\s\.]{3,50})",
        ],
        "registration_date": [
            r"(?:reg(?:istration)?\s*date|date\s*of\s*reg)\s*:?\s*([\d]{1,2}[\/\-\.][\d]{1,2}[\/\-\.][\d]{2,4})",
        ],
        "expiry_date": [
            r"(?:expiry|expiration|valid\s+until|valid\s+through)\s*:?\s*([\d]{1,2}[\/\-\.][\d]{1,2}[\/\-\.][\d]{2,4})",
        ],
        "vehicle_make": [
            r"(?:make|manufacturer)\s*:?\s*([A-Za-z]{2,20})",
        ],
        "vehicle_model": [
            r"(?:model)\s*:?\s*([A-Za-z0-9\s\-]{2,30})",
        ],
        "vehicle_color": [
            r"(?:color|colour)\s*:?\s*([A-Za-z]{3,15})",
        ],
    }

    for field_name, field_patterns in patterns.items():
        for pattern in field_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                fields[field_name] = match.group(1).strip()
                break

    return fields


def _validate_date_field(date_str: str) -> dict:
    formats = ["%d/%m/%Y", "%m/%d/%Y", "%d-%m-%Y", "%d.%m.%Y", "%Y-%m-%d"]
    for fmt in formats:
        try:
            dt = datetime.strptime(date_str.strip(), fmt)
            return {
                "valid": True,
                "date": dt.strftime("%Y-%m-%d"),
                "is_expired": dt < datetime.now(),
            }
        except ValueError:
            continue
    return {"valid": False, "date": date_str, "is_expired": None}


def parse_pdf_document(file_path: str, country_code: Optional[str] = None) -> dict:
    if not os.path.exists(file_path):
        return {
            "success": False,
            "error": "File not found",
            "fields": {},
            "confidence": 0.0,
            "field_completeness": 0.0,
        }

    text = _extract_pdf_text(file_path)
    if text.startswith("PDF_ERROR"):
        return {
            "success": False,
            "error": text,
            "fields": {},
            "confidence": 0.0,
            "field_completeness": 0.0,
        }

    fields = _extract_fields_from_text(text, country_code)

    # Date validations
    date_validations = {}
    for field in ["registration_date", "expiry_date"]:
        if field in fields:
            date_validations[field] = _validate_date_field(fields[field])

    from app.modules.country_configs import get_required_fields
    required = get_required_fields(country_code or "USA")
    found = sum(1 for f in required if f in fields or any(f in k for k in fields.keys()))
    field_completeness = found / len(required) if required else 0.5

    confidence = min(1.0, 0.4 + field_completeness * 0.6)

    return {
        "success": True,
        "raw_text_preview": text[:500],
        "fields": fields,
        "date_validations": date_validations,
        "field_completeness": round(field_completeness, 3),
        "confidence": round(confidence, 3),
        "required_fields": required,
        "missing_fields": [f for f in required if f not in fields],
    }


def parse_structured_record(data: dict, country_code: Optional[str] = None) -> dict:
    if not data:
        return {"success": False, "fields": {}, "confidence": 0.0, "field_completeness": 0.0}

    from app.modules.country_configs import get_required_fields
    required = get_required_fields(country_code or "USA")

    # Flatten nested keys
    flat = {}
    for k, v in data.items():
        flat[k.lower().replace(" ", "_")] = v

    found_count = 0
    matched_fields = {}
    for req_field in required:
        for k, v in flat.items():
            if req_field in k or k in req_field:
                matched_fields[req_field] = str(v)
                found_count += 1
                break

    if not matched_fields:
        matched_fields = flat

    field_completeness = found_count / len(required) if required else 0.7
    confidence = 0.5 + field_completeness * 0.5

    date_validations = {}
    for field in ["registration_date", "expiry_date", "expiry", "reg_date"]:
        if field in flat:
            date_validations[field] = _validate_date_field(str(flat[field]))

    return {
        "success": True,
        "fields": matched_fields,
        "raw_fields": flat,
        "date_validations": date_validations,
        "field_completeness": round(field_completeness, 3),
        "confidence": round(confidence, 3),
        "required_fields": required,
        "missing_fields": [f for f in required if f not in matched_fields],
    }
