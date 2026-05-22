"""Seed known corridor routes for journey feasibility analysis."""
import uuid
from app.models.db_models import LocationRoute


def seed_location_routes(db):
    if db.query(LocationRoute).count() > 0:
        return

    corridors = [
        # ── India ──────────────────────────────────────────────────────────────
        # Bangalore: Electronic City → Hosur (NH-44, ~7 km, urban highway)
        {"origin": "Electronic City", "destination": "Hosur",
         "distance_km": 7.0, "speed_limit_kmh": 60, "max_realistic_kmh": 80,
         "country_code": "IND", "corridor_type": "urban"},

        # Delhi NCR cordon pairs (matching ANPR study sites)
        {"origin": "NH-44 North Entry", "destination": "NH-19 South Entry",
         "distance_km": 28.0, "speed_limit_kmh": 80, "max_realistic_kmh": 110,
         "country_code": "IND", "corridor_type": "highway"},
        {"origin": "NH-44 North Entry", "destination": "NH-48 West Entry",
         "distance_km": 35.0, "speed_limit_kmh": 80, "max_realistic_kmh": 110,
         "country_code": "IND", "corridor_type": "highway"},
        {"origin": "NH-44 North Entry", "destination": "NH-24 East Entry",
         "distance_km": 25.0, "speed_limit_kmh": 80, "max_realistic_kmh": 110,
         "country_code": "IND", "corridor_type": "highway"},
        {"origin": "NH-48 West Entry", "destination": "NH-19 South Entry",
         "distance_km": 42.0, "speed_limit_kmh": 80, "max_realistic_kmh": 110,
         "country_code": "IND", "corridor_type": "highway"},
        {"origin": "NH-48 West Entry", "destination": "NH-24 East Entry",
         "distance_km": 38.0, "speed_limit_kmh": 80, "max_realistic_kmh": 110,
         "country_code": "IND", "corridor_type": "highway"},
        {"origin": "NH-19 South Entry", "destination": "NH-24 East Entry",
         "distance_km": 32.0, "speed_limit_kmh": 80, "max_realistic_kmh": 110,
         "country_code": "IND", "corridor_type": "highway"},

        # ── Australia — Sydney CBD Cordon ──────────────────────────────────────
        {"origin": "North Gateway — Harbour Bridge", "destination": "South Gateway — Southern Cross Drive",
         "distance_km": 7.5, "speed_limit_kmh": 50, "max_realistic_kmh": 80,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "North Gateway — Harbour Bridge", "destination": "East Gateway — New South Head Rd",
         "distance_km": 5.2, "speed_limit_kmh": 50, "max_realistic_kmh": 70,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "North Gateway — Harbour Bridge", "destination": "West Gateway — Parramatta Rd",
         "distance_km": 14.0, "speed_limit_kmh": 60, "max_realistic_kmh": 90,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "South Gateway — Southern Cross Drive", "destination": "East Gateway — New South Head Rd",
         "distance_km": 4.5, "speed_limit_kmh": 50, "max_realistic_kmh": 70,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "South Gateway — Southern Cross Drive", "destination": "West Gateway — Parramatta Rd",
         "distance_km": 9.8, "speed_limit_kmh": 60, "max_realistic_kmh": 90,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "East Gateway — New South Head Rd", "destination": "West Gateway — Parramatta Rd",
         "distance_km": 11.0, "speed_limit_kmh": 60, "max_realistic_kmh": 90,
         "country_code": "AUS", "corridor_type": "urban"},

        # ── UK — M25 Journey Time Study ────────────────────────────────────────
        {"origin": "J10 — Wisley", "destination": "J12 — M3",
         "distance_km": 29.0, "speed_limit_kmh": 112, "max_realistic_kmh": 150,
         "country_code": "UK", "corridor_type": "highway"},
        {"origin": "J12 — M3", "destination": "J14 — Heathrow",
         "distance_km": 24.0, "speed_limit_kmh": 112, "max_realistic_kmh": 150,
         "country_code": "UK", "corridor_type": "highway"},
        {"origin": "J14 — Heathrow", "destination": "J16 — M40",
         "distance_km": 20.0, "speed_limit_kmh": 112, "max_realistic_kmh": 150,
         "country_code": "UK", "corridor_type": "highway"},
        {"origin": "J10 — Wisley", "destination": "J14 — Heathrow",
         "distance_km": 53.0, "speed_limit_kmh": 112, "max_realistic_kmh": 150,
         "country_code": "UK", "corridor_type": "highway"},
        {"origin": "J10 — Wisley", "destination": "J16 — M40",
         "distance_km": 73.0, "speed_limit_kmh": 112, "max_realistic_kmh": 150,
         "country_code": "UK", "corridor_type": "highway"},
        {"origin": "J12 — M3", "destination": "J16 — M40",
         "distance_km": 44.0, "speed_limit_kmh": 112, "max_realistic_kmh": 150,
         "country_code": "UK", "corridor_type": "highway"},

        # ── Australia — Brisbane River Crossings ───────────────────────────────
        {"origin": "Story Bridge", "destination": "William Jolly Bridge",
         "distance_km": 4.8, "speed_limit_kmh": 50, "max_realistic_kmh": 70,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "Story Bridge", "destination": "Go Between Bridge",
         "distance_km": 6.5, "speed_limit_kmh": 50, "max_realistic_kmh": 70,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "Story Bridge", "destination": "Kurilpa Bridge",
         "distance_km": 7.2, "speed_limit_kmh": 50, "max_realistic_kmh": 70,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "William Jolly Bridge", "destination": "Go Between Bridge",
         "distance_km": 2.1, "speed_limit_kmh": 50, "max_realistic_kmh": 65,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "William Jolly Bridge", "destination": "Kurilpa Bridge",
         "distance_km": 2.9, "speed_limit_kmh": 50, "max_realistic_kmh": 65,
         "country_code": "AUS", "corridor_type": "urban"},
        {"origin": "Go Between Bridge", "destination": "Kurilpa Bridge",
         "distance_km": 1.2, "speed_limit_kmh": 50, "max_realistic_kmh": 60,
         "country_code": "AUS", "corridor_type": "urban"},
    ]

    for c in corridors:
        db.add(LocationRoute(id=str(uuid.uuid4()), **c))
    db.commit()
    print(f"[seed] Location routes seeded: {db.query(LocationRoute).count()} routes")
