import re
from typing import Optional

COUNTRY_CONFIGS = {
    "USA": {
        "name": "United States",
        "flag": "🇺🇸",
        "plate_patterns": [
            r"^[A-Z]{3}[0-9]{4}$",
            r"^[0-9]{1,3}[A-Z]{3}[0-9]{0,4}$",
            r"^[A-Z0-9]{2,8}$",
        ],
        "plate_example": "ABC1234",
        "script": "latin",
        "required_doc_fields": ["plate_number", "vin", "owner_name", "registration_date", "expiry_date", "state"],
        "vin_length": 17,
        "registry_api": "mock_usa_dmv",
        "max_plate_chars": 8,
        "min_plate_chars": 2,
        "vehicle_types": ["sedan", "suv", "truck", "motorcycle", "commercial", "rv"],
        "doc_date_format": "%m/%d/%Y",
        "confidence_weight": {"lpr": 0.35, "doc": 0.25, "cross_ref": 0.30, "visual": 0.10},
        "sanctions_check": True,
        "interpol_check": True,
    },
    "UK": {
        "name": "United Kingdom",
        "flag": "🇬🇧",
        "plate_patterns": [
            r"^[A-Z]{2}[0-9]{2}\s?[A-Z]{3}$",
            r"^[A-Z][0-9]{1,3}[A-Z]{3}$",
            r"^[A-Z]{3}[0-9]{1,3}[A-Z]$",
        ],
        "plate_example": "AB12 CDE",
        "script": "latin",
        "required_doc_fields": ["plate_number", "vin", "owner_name", "registration_date", "expiry_date", "dvla_ref"],
        "vin_length": 17,
        "registry_api": "mock_uk_dvla",
        "max_plate_chars": 8,
        "min_plate_chars": 5,
        "vehicle_types": ["saloon", "hatchback", "estate", "suv", "van", "motorcycle"],
        "doc_date_format": "%d/%m/%Y",
        "confidence_weight": {"lpr": 0.35, "doc": 0.25, "cross_ref": 0.30, "visual": 0.10},
        "sanctions_check": True,
        "interpol_check": True,
    },
    "DEU": {
        "name": "Germany",
        "flag": "🇩🇪",
        "plate_patterns": [
            r"^[A-ZÄÖÜ]{1,3}-[A-Z]{1,2}\s?[0-9]{1,4}[EH]?$",
            r"^[A-ZÄÖÜ]{1,3}[A-Z]{1,2}[0-9]{1,4}$",
        ],
        "plate_example": "B-AB 1234",
        "script": "latin",
        "required_doc_fields": ["plate_number", "vin", "owner_name", "registration_date", "hauptuntersuchung_date", "zulassungsstelle"],
        "vin_length": 17,
        "registry_api": "mock_kba_germany",
        "max_plate_chars": 10,
        "min_plate_chars": 4,
        "vehicle_types": ["pkw", "lkw", "motorrad", "bus", "anhaenger"],
        "doc_date_format": "%d.%m.%Y",
        "confidence_weight": {"lpr": 0.30, "doc": 0.30, "cross_ref": 0.30, "visual": 0.10},
        "sanctions_check": True,
        "interpol_check": True,
    },
    "IND": {
        "name": "India",
        "flag": "🇮🇳",
        "plate_patterns": [
            r"^[A-Z]{2}[0-9]{2}[A-Z]{1,2}[0-9]{4}$",
            r"^[A-Z]{2}[0-9]{2}[A-Z]{2}[0-9]{4}$",
            r"^[0-9]{2}BH[0-9]{4}[A-Z]{1,2}$",
        ],
        "plate_example": "MH12AB1234",
        "script": "latin",
        "state_codes": ["MH", "DL", "KA", "TN", "UP", "GJ", "RJ", "WB", "AP", "TS",
                        "KL", "HR", "PB", "MP", "OD", "BR", "JH", "CG", "AS", "HP"],
        "required_doc_fields": ["plate_number", "chassis_number", "owner_name", "registration_date",
                                  "fitness_expiry", "insurance_expiry", "rc_number", "rto_code"],
        "vin_length": 17,
        "registry_api": "mock_vahan_india",
        "max_plate_chars": 10,
        "min_plate_chars": 8,
        "vehicle_types": ["car", "two_wheeler", "commercial", "bus", "tractor", "e_vehicle"],
        "doc_date_format": "%d-%m-%Y",
        "confidence_weight": {"lpr": 0.30, "doc": 0.25, "cross_ref": 0.35, "visual": 0.10},
        "sanctions_check": False,
        "interpol_check": True,
    },
    "AUS": {
        "name": "Australia",
        "flag": "🇦🇺",
        "plate_patterns": [
            r"^[A-Z]{3}[0-9]{3}$",           # NSW/SA/TAS/NT: ABC123
            r"^[0-9]{3}[A-Z]{3}$",           # QLD: 123ABC
            r"^[A-Z]{2}[0-9]{2}[A-Z]{2}$",  # VIC: AB12CD
            r"^[0-9][A-Z]{3}[0-9]{3}$",      # WA: 1ABC123
            r"^[A-Z]{3}[0-9]{2}[A-Z]$",      # ACT: ABC12D
            r"^[A-Z0-9]{5,7}$",              # generic fallback
        ],
        "plate_example": "ABC123 or 123ABC",
        "script": "latin",
        "states": ["NSW", "VIC", "QLD", "SA", "WA", "TAS", "NT", "ACT"],
        "required_doc_fields": ["plate_number", "vin", "owner_name", "registration_date",
                                  "expiry_date", "state", "ctp_insurance"],
        "vin_length": 17,
        "registry_api": "mock_nevdis_australia",
        "max_plate_chars": 7,
        "min_plate_chars": 5,
        "vehicle_types": ["passenger", "suv", "ute", "van", "truck", "motorcycle", "caravan"],
        "doc_date_format": "%d/%m/%Y",
        "confidence_weight": {"lpr": 0.35, "doc": 0.25, "cross_ref": 0.30, "visual": 0.10},
        "sanctions_check": True,
        "interpol_check": True,
    },
    "UAE": {
        "name": "United Arab Emirates",
        "flag": "🇦🇪",
        "plate_patterns": [
            r"^\d{1,5}$",
            r"^[A-Z]{1,2}\s?\d{1,5}$",
            r"^\d{1,5}\s?[A-Z]{0,2}$",
        ],
        "plate_example": "12345 or A 12345",
        "script": "latin_arabic",
        "emirates": ["ABU DHABI", "DUBAI", "SHARJAH", "AJMAN", "UMM AL QUWAIN", "RAS AL KHAIMAH", "FUJAIRAH"],
        "required_doc_fields": ["plate_number", "chassis_number", "owner_name", "registration_date",
                                  "expiry_date", "emirate", "vehicle_category"],
        "vin_length": 17,
        "registry_api": "mock_rta_uae",
        "max_plate_chars": 8,
        "min_plate_chars": 1,
        "vehicle_types": ["private", "commercial", "motorcycle", "taxi", "bus", "diplomatic"],
        "doc_date_format": "%d/%m/%Y",
        "confidence_weight": {"lpr": 0.30, "doc": 0.25, "cross_ref": 0.35, "visual": 0.10},
        "sanctions_check": True,
        "interpol_check": True,
    },
}


def detect_country_from_plate(plate: str) -> Optional[str]:
    plate_clean = plate.upper().strip().replace(" ", "")
    scores = {}
    for country_code, config in COUNTRY_CONFIGS.items():
        for pattern in config["plate_patterns"]:
            if re.match(pattern, plate.upper().strip()):
                scores[country_code] = scores.get(country_code, 0) + 1
    if scores:
        return max(scores, key=scores.get)
    if len(plate_clean) >= 8 and plate_clean[:2].isalpha() and plate_clean[2:4].isdigit():
        if plate_clean[:2] in COUNTRY_CONFIGS["IND"].get("state_codes", []):
            return "IND"
    return None


def validate_plate_format(plate: str, country_code: str) -> dict:
    config = COUNTRY_CONFIGS.get(country_code)
    if not config:
        return {"valid": False, "reason": "Unknown country", "score": 0.0}

    plate_clean = plate.upper().strip()
    if len(plate_clean) < config["min_plate_chars"] or len(plate_clean) > config["max_plate_chars"] + 2:
        return {"valid": False, "reason": f"Plate length {len(plate_clean)} outside valid range", "score": 0.2}

    for pattern in config["plate_patterns"]:
        if re.match(pattern, plate_clean) or re.match(pattern, plate_clean.replace(" ", "")):
            return {"valid": True, "reason": "Format matches country pattern", "score": 1.0}

    return {"valid": False, "reason": "Plate format does not match known patterns", "score": 0.3}


def get_required_fields(country_code: str) -> list:
    config = COUNTRY_CONFIGS.get(country_code, {})
    return config.get("required_doc_fields", ["plate_number", "owner_name", "registration_date", "expiry_date"])


def get_confidence_weights(country_code: str) -> dict:
    config = COUNTRY_CONFIGS.get(country_code, {})
    return config.get("confidence_weight", {"lpr": 0.30, "doc": 0.30, "cross_ref": 0.30, "visual": 0.10})
