"""
Registry client — real API for DVLA (UK), smart mocks for all others.

To enable DVLA live lookup:
  DVLA_API_KEY=<key>   in backend/.env
  Get a free key at https://developer-portal.driver-vehicle-licensing.api.gov.uk/
"""

import re
import random
import hashlib
import urllib.request
import urllib.error
import json
from datetime import datetime, timedelta
from typing import Optional


# ── Helpers ──────────────────────────────────────────────────────────────────

def _seed(plate: str, country: str, offset: int = 0) -> random.Random:
    digest = int(hashlib.md5(f"{plate}{country}{offset}".encode()).hexdigest(), 16)
    r = random.Random(digest)
    return r


def _future_date(r: random.Random, min_days=30, max_days=730) -> str:
    days = r.randint(min_days, max_days)
    return (datetime.utcnow() + timedelta(days=days)).strftime("%Y-%m-%d")


def _past_date(r: random.Random, min_days=1, max_days=365) -> str:
    days = r.randint(min_days, max_days)
    return (datetime.utcnow() - timedelta(days=days)).strftime("%Y-%m-%d")


# ── DVLA (UK) — Real API ─────────────────────────────────────────────────────

def _dvla_lookup(plate: str, api_key: str) -> dict:
    """Live lookup against DVLA Vehicle Enquiry Service."""
    clean = re.sub(r"\s", "", plate).upper()
    url = "https://driver-vehicle-licensing.api.gov.uk/vehicle-enquiry/v1/vehicles"
    payload = json.dumps({"registrationNumber": clean}).encode()
    req = urllib.request.Request(
        url,
        data=payload,
        headers={
            "x-api-key": api_key,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read())
            return {
                "found": True,
                "source": "DVLA (live)",
                "make": data.get("make"),
                "colour": data.get("colour"),
                "year_of_manufacture": data.get("yearOfManufacture"),
                "fuel_type": data.get("fuelType"),
                "engine_capacity_cc": data.get("engineCapacity"),
                "co2_emissions": data.get("co2Emissions"),
                "tax_status": data.get("taxStatus"),
                "tax_due_date": data.get("taxDueDate"),
                "mot_status": data.get("motStatus"),
                "mot_expiry": data.get("motExpiryDate"),
                "marked_for_export": data.get("markedForExport", False),
                "type_approval": data.get("typeApproval"),
                "wheel_plan": data.get("wheelplan"),
                "month_of_first_registration": data.get("monthOfFirstRegistration"),
                "stolen": False,
                "sanctions_match": False,
                "registration_expired": data.get("taxStatus", "").lower() in ("sorn", "untaxed"),
                "confidence": 0.98,
            }
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return {"found": False, "source": "DVLA (live)", "reason": "Plate not found in DVLA database"}
        raise RuntimeError(f"DVLA API error {e.code}: {e.reason}")
    except Exception as e:
        raise RuntimeError(f"DVLA API unreachable: {e}")


# ── Smart country-specific mocks ─────────────────────────────────────────────

def _mock_uk(plate: str) -> dict:
    r = _seed(plate, "UK")
    hit = r.random() > 0.12
    if not hit:
        return {"found": False, "source": "DVLA (mock)", "reason": "Plate not found"}
    stolen = r.random() < 0.03
    sorn = r.random() < 0.06
    mot_expired = r.random() < 0.08
    makes = ["FORD", "VAUXHALL", "BMW", "VOLKSWAGEN", "TOYOTA", "MERCEDES-BENZ", "AUDI", "HONDA"]
    colours = ["BLACK", "WHITE", "SILVER", "BLUE", "RED", "GREY", "GREEN"]
    fuels = ["PETROL", "DIESEL", "ELECTRIC", "HYBRID ELECTRIC"]
    year = r.randint(2005, 2024)
    return {
        "found": True, "source": "DVLA (mock)",
        "make": r.choice(makes),
        "colour": r.choice(colours),
        "year_of_manufacture": year,
        "fuel_type": r.choice(fuels),
        "engine_capacity_cc": r.choice([999, 1200, 1400, 1600, 1998, 2000, 2996]),
        "co2_emissions": r.randint(90, 220),
        "tax_status": "SORN" if sorn else "Taxed",
        "tax_due_date": _future_date(r, 1, 365) if not sorn else None,
        "mot_status": "No details held by DVLA" if mot_expired else "Valid",
        "mot_expiry": _past_date(r) if mot_expired else _future_date(r),
        "marked_for_export": r.random() < 0.01,
        "type_approval": r.choice(["M1", "N1"]),
        "month_of_first_registration": f"{year}-{r.randint(1,12):02d}",
        "stolen": stolen,
        "sanctions_match": False,
        "registration_expired": sorn,
        "confidence": round(r.uniform(0.85, 0.97), 3),
    }


def _mock_india(plate: str) -> dict:
    r = _seed(plate, "IND")
    hit = r.random() > 0.10
    if not hit:
        return {"found": False, "source": "VAHAN (mock)", "reason": "Plate not found in VAHAN database"}
    stolen = r.random() < 0.025
    fitness_expired = r.random() < 0.12
    insurance_expired = r.random() < 0.09
    states = ["Maharashtra", "Delhi", "Karnataka", "Tamil Nadu", "Uttar Pradesh",
              "Gujarat", "Rajasthan", "West Bengal", "Telangana", "Kerala"]
    makes = ["Maruti Suzuki", "Hyundai", "Tata", "Mahindra", "Honda", "Toyota", "Bajaj", "Hero"]
    body_types = ["SALOON", "HATCH BACK", "SUV", "MPV", "PICK UP", "TWO WHEELER"]
    norm = r.choice(["BS6", "BS4", "BS3"])
    year = r.randint(2008, 2024)
    hypo = r.random() < 0.35
    return {
        "found": True, "source": "VAHAN (mock)",
        "registered_state": r.choice(states),
        "owner_name": f"Owner {abs(hash(plate)) % 9999:04d}",
        "vehicle_class": r.choice(body_types),
        "maker_model": f"{r.choice(makes)} {r.choice(['Swift','i20','Nexon','Creta','City','Innova','Pulsar','Splendor'])}",
        "year_of_manufacture": year,
        "fuel_type": r.choice(["PETROL", "DIESEL", "CNG", "ELECTRIC"]),
        "engine_no": f"K{r.randint(10000,99999)}A{r.randint(100,999)}",
        "chassis_no": f"MA3{r.randint(100000,999999)}",
        "emission_norm": norm,
        "rc_status": "ACTIVE" if not fitness_expired else "SUSPENDED",
        "fitness_upto": _past_date(r) if fitness_expired else _future_date(r, 30, 1095),
        "insurance_upto": _past_date(r, 1, 60) if insurance_expired else _future_date(r, 30, 365),
        "hypothecation": {"status": "YES", "financier": r.choice(["HDFC Bank", "SBI", "ICICI Bank", "Bajaj Finance"])} if hypo else {"status": "NO"},
        "noc_details": "NOC NOT REQUIRED",
        "stolen": stolen,
        "sanctions_match": r.random() < 0.005,
        "registration_expired": fitness_expired,
        "confidence": round(r.uniform(0.82, 0.96), 3),
    }


def _mock_usa(plate: str) -> dict:
    r = _seed(plate, "USA")
    hit = r.random() > 0.10
    if not hit:
        return {"found": False, "source": "NMVTIS (mock)", "reason": "VIN/plate not found"}
    stolen = r.random() < 0.02
    salvage = r.random() < 0.04
    states = ["CA", "TX", "FL", "NY", "IL", "PA", "OH", "GA", "NC", "MI",
              "WA", "AZ", "CO", "NV", "OR", "MN", "WI", "MO", "TN", "IN"]
    makes = ["FORD", "CHEVROLET", "TOYOTA", "HONDA", "DODGE", "GMC", "RAM", "NISSAN", "JEEP", "HYUNDAI"]
    colors = ["BLACK", "WHITE", "SILVER", "GRAY", "BLUE", "RED", "BROWN", "GOLD", "GREEN"]
    year = r.randint(2003, 2024)
    reg_expired = r.random() < 0.08
    return {
        "found": True, "source": "NMVTIS (mock)",
        "state_of_title": r.choice(states),
        "vehicle_year": year,
        "make": r.choice(makes),
        "body_style": r.choice(["4D SEDAN", "2D COUPE", "4D SUV", "PICKUP", "MINIVAN", "WAGON"]),
        "color": r.choice(colors),
        "fuel_type": r.choice(["GASOLINE", "DIESEL", "ELECTRIC", "HYBRID"]),
        "odometer_reading": f"{r.randint(5000, 180000):,} miles",
        "title_issue_date": _past_date(r, 30, 3650),
        "brand_history": "SALVAGE" if salvage else "CLEAN",
        "junk_salvage_history": salvage,
        "total_loss": salvage and r.random() < 0.5,
        "registration_status": "EXPIRED" if reg_expired else "ACTIVE",
        "registration_expiry": _past_date(r) if reg_expired else _future_date(r, 30, 365),
        "stolen": stolen,
        "sanctions_match": False,
        "registration_expired": reg_expired,
        "confidence": round(r.uniform(0.80, 0.95), 3),
    }


def _mock_germany(plate: str) -> dict:
    r = _seed(plate, "DEU")
    hit = r.random() > 0.08
    if not hit:
        return {"found": False, "source": "KBA (mock)", "reason": "Kennzeichen nicht gefunden"}
    stolen = r.random() < 0.015
    hu_expired = r.random() < 0.07
    makes = ["VOLKSWAGEN", "BMW", "MERCEDES-BENZ", "AUDI", "OPEL", "FORD", "SEAT", "SKODA", "PORSCHE"]
    emission_classes = ["Euro 6", "Euro 5", "Euro 4", "Euro 6d"]
    year = r.randint(2005, 2024)
    return {
        "found": True, "source": "KBA (mock)",
        "zulassungsbehörde": f"{plate[:2]}-Zulassungsstelle",
        "hersteller": r.choice(makes),
        "fahrzeugklasse": r.choice(["PKW", "LKW", "KOM", "KRD"]),
        "erstzulassung": f"{year}-{r.randint(1,12):02d}",
        "hubraum_ccm": r.choice([1000, 1200, 1395, 1598, 1968, 1995, 2998]),
        "kraftstoffart": r.choice(["Benzin", "Diesel", "Elektro", "Hybrid"]),
        "emissionsklasse": r.choice(emission_classes),
        "co2_g_km": r.randint(85, 215),
        "hauptuntersuchung_faellig": _past_date(r) if hu_expired else _future_date(r),
        "hauptuntersuchung_status": "ÜBERFÄLLIG" if hu_expired else "GÜLTIG",
        "kfz_steuer_status": r.choice(["Entrichtet", "Befreit"]),
        "stolen": stolen,
        "sanctions_match": False,
        "registration_expired": hu_expired,
        "confidence": round(r.uniform(0.88, 0.98), 3),
    }


def _mock_australia(plate: str) -> dict:
    r = _seed(plate, "AUS")
    hit = r.random() > 0.09
    if not hit:
        return {"found": False, "source": "NEVDIS (mock)", "reason": "Plate not found in NEVDIS database"}
    stolen = r.random() < 0.018
    reg_expired = r.random() < 0.08
    wov = r.random() < 0.04   # Written-off vehicle
    ctp_expired = r.random() < 0.06
    states = ["NSW", "VIC", "QLD", "SA", "WA", "TAS", "NT", "ACT"]
    makes = ["TOYOTA", "FORD", "HOLDEN", "MITSUBISHI", "MAZDA", "HYUNDAI", "NISSAN", "SUBARU", "KIA", "HONDA"]
    body_types = ["SEDAN", "HATCHBACK", "SUV", "UTE", "VAN", "WAGON", "COUPE", "CONVERTIBLE"]
    colours = ["WHITE", "SILVER", "GREY", "BLACK", "BLUE", "RED", "GREEN", "ORANGE", "BROWN"]
    ctp_insurers = ["NRMA Insurance", "AAMI", "GIO", "QBE", "Allianz", "RACV", "RAA", "RAC WA"]
    fuel_types = ["PETROL", "DIESEL", "HYBRID", "ELECTRIC", "LPG"]
    year = r.randint(2000, 2024)
    state = r.choice(states)
    return {
        "found": True, "source": "NEVDIS (mock)",
        "state_of_registration": state,
        "vehicle_make": r.choice(makes),
        "body_type": r.choice(body_types),
        "year_of_manufacture": year,
        "colour": r.choice(colours),
        "fuel_type": r.choice(fuel_types),
        "engine_capacity_cc": r.choice([1000, 1196, 1340, 1496, 1598, 1796, 1998, 2494, 2996, 3498]),
        "vin": f"JT{r.randint(100000000000000, 999999999999999)}",
        "compliance_plate_date": f"{year}-{r.randint(1,12):02d}",
        "registration_status": "EXPIRED" if reg_expired else "CURRENT",
        "registration_expiry": _past_date(r) if reg_expired else _future_date(r, 30, 365),
        "ctp_insurance_status": "EXPIRED" if ctp_expired else "CURRENT",
        "ctp_insurer": r.choice(ctp_insurers),
        "written_off_status": "STATUTORY WRITE-OFF" if wov else "NOT WRITTEN OFF",
        "written_off_vehicle": wov,
        "ppsr_encumbrance": r.random() < 0.22,  # Personal Property Securities Register (finance)
        "ppsr_details": {"financier": r.choice(["ANZ", "CBA", "NAB", "Westpac", "Toyota Finance", "Macquarie"])} if r.random() < 0.22 else None,
        "roadworthy_required": state in ("VIC", "QLD", "SA"),
        "stolen": stolen,
        "sanctions_match": False,
        "registration_expired": reg_expired or ctp_expired,
        "confidence": round(r.uniform(0.87, 0.97), 3),
    }


def _mock_uae(plate: str) -> dict:
    r = _seed(plate, "UAE")
    hit = r.random() > 0.10
    if not hit:
        return {"found": False, "source": "RTA (mock)", "reason": "Plate not found in RTA database"}
    stolen = r.random() < 0.01
    mulkiya_expired = r.random() < 0.09
    emirates = ["Dubai", "Abu Dhabi", "Sharjah", "Ajman", "Ras Al Khaimah", "Fujairah", "Umm Al Quwain"]
    makes = ["TOYOTA", "NISSAN", "FORD", "CHEVROLET", "GMC", "MITSUBISHI", "KIA", "LEXUS", "LAND ROVER"]
    categories = ["Private", "Export", "Taxi", "Tourist", "Diplomatic", "Motorcycle"]
    year = r.randint(2008, 2024)
    ins_expired = r.random() < 0.06
    return {
        "found": True, "source": "RTA/MOI (mock)",
        "emirate": r.choice(emirates),
        "plate_category": r.choice(categories),
        "owner_type": r.choice(["Individual", "Corporate"]),
        "vehicle_make": r.choice(makes),
        "model_year": year,
        "fuel_type": r.choice(["PETROL", "DIESEL", "HYBRID", "ELECTRIC"]),
        "color": r.choice(["White", "Silver", "Black", "Grey", "Blue", "Red", "Beige"]),
        "mulkiya_expiry": _past_date(r) if mulkiya_expired else _future_date(r, 30, 365),
        "mulkiya_status": "EXPIRED" if mulkiya_expired else "ACTIVE",
        "insurance_status": "EXPIRED" if ins_expired else "VALID",
        "insurance_company": r.choice(["AXA Gulf", "Al Sagr", "Daman", "Oman Insurance", "RSA Insurance"]),
        "salik_account": r.choice(["Active", "Inactive", "None"]),
        "fines_outstanding": r.randint(0, 5) * 400,
        "stolen": stolen,
        "sanctions_match": r.random() < 0.005,
        "registration_expired": mulkiya_expired,
        "confidence": round(r.uniform(0.85, 0.97), 3),
    }


# ── Public API ────────────────────────────────────────────────────────────────

def registry_lookup(plate: str, country_code: Optional[str], dvla_api_key: str = "") -> dict:
    """
    Look up a plate in the appropriate national registry.
    Returns a normalised dict with at minimum:
      found, stolen, sanctions_match, registration_expired, confidence, source
    """
    if not plate:
        return {"found": False, "source": "none", "reason": "No plate provided"}

    clean = re.sub(r"[\s\-\.]", "", plate).upper()
    cc = (country_code or "USA").upper()

    # UK — try real DVLA first, fall back to mock
    if cc == "UK":
        if dvla_api_key:
            try:
                return _dvla_lookup(clean, dvla_api_key)
            except RuntimeError as e:
                return {"found": False, "source": "DVLA (live — error)", "reason": str(e)}
        return _mock_uk(clean)

    if cc == "IND":
        return _mock_india(clean)
    if cc == "USA":
        return _mock_usa(clean)
    if cc == "DEU":
        return _mock_germany(clean)
    if cc == "UAE":
        return _mock_uae(clean)
    if cc == "AUS":
        return _mock_australia(clean)

    # Generic fallback for other countries
    r = _seed(clean, cc)
    hit = r.random() > 0.15
    if not hit:
        return {"found": False, "source": f"Registry ({cc} — mock)", "reason": "Plate not found"}
    return {
        "found": True, "source": f"Registry ({cc} — mock)",
        "stolen": r.random() < 0.03,
        "sanctions_match": r.random() < 0.02,
        "registration_expired": r.random() < 0.10,
        "confidence": round(r.uniform(0.75, 0.95), 3),
    }
