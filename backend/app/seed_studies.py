"""Seed data for all 5 traffic study types."""
import uuid, random
from datetime import datetime, timedelta

from app.models.db_models import (
    TrafficStudy, StudyType, StudyStatus,
    TMCRecord, QueueRecord, PedestrianRecord, ANPRCapture, ParkingObservation
)


def _uid():
    return str(uuid.uuid4())


def _ref(prefix):
    return f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"


def _dt(base_date, hour, minute=0):
    return f"{base_date}T{hour:02d}:{minute:02d}:00"


# ── TMC Studies ──────────────────────────────────────────────────────────────

TMC_STUDIES = [
    {"site": "Railway Road / High Street Intersection", "city": "Sydney", "cc": "AUS", "client": "Transport for NSW"},
    {"site": "St Kilda Road / Commercial Road Intersection", "city": "Melbourne", "cc": "AUS", "client": "VicRoads"},
    {"site": "Andheri Kurla Road / JVLR Junction", "city": "Mumbai", "cc": "IND", "client": "MMRDA"},
    {"site": "Outer Ring Road / Marathahalli Junction", "city": "Bangalore", "cc": "IND", "client": "BBMP"},
    {"site": "A40 / A406 North Circular Junction", "city": "London", "cc": "UK",  "client": "Transport for London"},
]

def _seed_tmc(db, study_id, base_date):
    approaches = ["N", "S", "E", "W"]
    movements  = ["L", "T", "R"]
    v_classes  = ["car", "lgv", "hgv", "bus", "motorcycle", "cyclist"]
    weights    = [60, 12, 8, 4, 10, 6]   # distribution %

    # AM peak 07:00–09:00 + PM peak 16:00–18:00 in 15-min intervals
    periods = [(7, 0), (7, 15), (7, 30), (7, 45),
               (8, 0), (8, 15), (8, 30), (8, 45),
               (16, 0), (16, 15), (16, 30), (16, 45),
               (17, 0), (17, 15), (17, 30), (17, 45)]

    records = []
    for (h, m) in periods:
        factor = 1.4 if h in (8, 17) else 1.0   # peak factor
        for approach in approaches:
            for movement in movements:
                for vc, w in zip(v_classes, weights):
                    base = random.randint(5, 45) * factor
                    cnt = max(0, int(base * w / 40 + random.gauss(0, 3)))
                    if vc in ("hgv", "bus") and movement == "L":
                        cnt = max(0, cnt - 3)
                    records.append(TMCRecord(
                        id=_uid(), study_id=study_id,
                        interval_start=_dt(base_date, h, m),
                        approach=approach, movement=movement,
                        vehicle_class=vc, count=cnt,
                    ))
    db.bulk_save_objects(records)


# ── Queue Length Studies ─────────────────────────────────────────────────────

QUEUE_STUDIES = [
    {"site": "Smith Street Signalised Intersection", "city": "Melbourne", "cc": "AUS", "client": "City of Yarra"},
    {"site": "Western Express Highway / Gokhale Road", "city": "Mumbai", "cc": "IND", "client": "MSRDC"},
    {"site": "Old Street Roundabout", "city": "London", "cc": "UK", "client": "City of London"},
    {"site": "Kingsford Smith Drive / Airport Link", "city": "Brisbane", "cc": "AUS", "client": "Brisbane City Council"},
]

def _seed_queue(db, study_id, base_date):
    approaches = ["Northbound", "Southbound", "Eastbound", "Westbound"]
    periods = [(7, 0), (7, 15), (7, 30), (7, 45),
               (8, 0), (8, 15), (8, 30), (8, 45),
               (12, 0), (12, 15), (12, 30), (12, 45),
               (17, 0), (17, 15), (17, 30), (17, 45)]
    records = []
    for (h, m) in periods:
        peak = h in (8, 17)
        for approach in approaches:
            max_q  = random.uniform(80, 220) if peak else random.uniform(20, 80)
            avg_q  = max_q * random.uniform(0.45, 0.70)
            max_v  = int(max_q / 6.5)
            avg_v  = round(avg_q / 6.5, 1)
            cycles = random.randint(4, 8)
            records.append(QueueRecord(
                id=_uid(), study_id=study_id,
                interval_start=_dt(base_date, h, m),
                approach=approach,
                max_queue_m=round(max_q, 1), avg_queue_m=round(avg_q, 1),
                max_vehicles=max_v, avg_vehicles=avg_v,
                cycle_count=cycles,
            ))
    db.bulk_save_objects(records)


# ── Pedestrian & Cyclist Studies ─────────────────────────────────────────────

PED_STUDIES = [
    {"site": "Central Station Pedestrian Crossings", "city": "Sydney", "cc": "AUS", "client": "Transport for NSW"},
    {"site": "Flinders Street Station Forecourt", "city": "Melbourne", "cc": "AUS", "client": "VicRoads"},
    {"site": "Connaught Place Crossing Survey", "city": "Delhi", "cc": "IND", "client": "NDMC"},
    {"site": "London Bridge Pedestrian Study", "city": "London", "cc": "UK", "client": "Transport for London"},
    {"site": "Queen Street Mall Activation Count", "city": "Brisbane", "cc": "AUS", "client": "Brisbane City Council"},
]

def _seed_pedestrian(db, study_id, base_date):
    crossings  = ["Crossing A (North leg)", "Crossing B (South leg)",
                  "Crossing C (East leg)", "Crossing D (West leg)"]
    directions = ["N→S", "S→N", "E→W", "W→E"]
    u_classes  = ["adult", "child", "wheelchair", "cyclist"]
    periods = [(h, m) for h in range(7, 20) for m in [0, 15, 30, 45]]

    records = []
    for (h, m) in periods:
        factor = 1.5 if h in (8, 9, 12, 13, 17, 18) else 0.8
        for crossing, direction in zip(crossings, directions):
            ped = int(random.gauss(40, 12) * factor)
            cyc = int(random.gauss(6, 3) * factor)
            records.append(PedestrianRecord(
                id=_uid(), study_id=study_id,
                interval_start=_dt(base_date, h, m),
                crossing_point=crossing, direction=direction,
                pedestrian_count=max(0, ped),
                cyclist_count=max(0, cyc),
                user_class=random.choice(u_classes),
            ))
    db.bulk_save_objects(records)


# ── ANPR Origin-Destination Studies ─────────────────────────────────────────

ANPR_STUDIES = [
    {"site": "Sydney CBD Cordon Study", "city": "Sydney", "cc": "AUS",
     "client": "Transport for NSW",
     "sites": ["North Gateway — Harbour Bridge", "South Gateway — Southern Cross Drive",
               "East Gateway — New South Head Rd", "West Gateway — Parramatta Rd"]},
    {"site": "M25 Junction 10-16 Journey Time Study", "city": "London", "cc": "UK",
     "client": "National Highways",
     "sites": ["J10 — Wisley", "J12 — M3", "J14 — Heathrow", "J16 — M40"]},
    {"site": "Delhi NCR Cordon Count", "city": "Delhi", "cc": "IND",
     "client": "DIMTS",
     "sites": ["NH-44 North Entry", "NH-48 West Entry", "NH-19 South Entry", "NH-24 East Entry"]},
    {"site": "Brisbane River Crossings OD Study", "city": "Brisbane", "cc": "AUS",
     "client": "Department of Transport and Main Roads",
     "sites": ["Story Bridge", "William Jolly Bridge", "Go Between Bridge", "Kurilpa Bridge"]},
]

def _seed_anpr(db, study_id, base_date, sites):
    v_classes = ["car"] * 65 + ["lgv"] * 15 + ["hgv"] * 8 + ["bus"] * 4 + ["motorcycle"] * 8
    plates_pool = [f"{''.join(random.choices('ABCDEFGHJKLMNPRSTUVWXYZ', k=3))}{random.randint(100,999)}"
                   for _ in range(800)]

    records = []
    for hour in range(6, 22):
        volume = int(random.gauss(60, 15) * (1.6 if hour in (8, 9, 17, 18) else 1.0))
        for _ in range(max(10, volume)):
            plate  = random.choice(plates_pool)
            site   = random.choice(sites)
            minute = random.randint(0, 59)
            speed  = round(random.gauss(62, 14), 1)
            jt     = None
            matched = None
            if random.random() < 0.55:
                dest = random.choice([s for s in sites if s != site])
                matched = dest
                jt = random.randint(120, 2400)
            records.append(ANPRCapture(
                id=_uid(), study_id=study_id,
                site_id=site[:6].upper().replace(" ", "_"),
                site_name=site,
                plate_number=plate,
                vehicle_class=random.choice(v_classes),
                captured_at=f"{base_date}T{hour:02d}:{minute:02d}:{random.randint(0,59):02d}",
                lane=f"Lane {random.randint(1,3)}",
                direction=random.choice(["inbound", "outbound"]),
                speed_kmh=max(20, speed),
                journey_time_s=jt,
                matched_site=matched,
            ))
    db.bulk_save_objects(records)


# ── Parking Studies ──────────────────────────────────────────────────────────

PARKING_STUDIES = [
    {"site": "CBD Surface Car Park — King Street", "city": "Sydney", "cc": "AUS",
     "client": "City of Sydney", "spaces": 120, "zones": ["Zone A — 2P", "Zone B — 1P", "Zone C — Loading"]},
    {"site": "Lygon Street Retail Parking Precinct", "city": "Melbourne", "cc": "AUS",
     "client": "City of Melbourne", "spaces": 85, "zones": ["1P Mon–Sat", "2P Mon–Sat", "Disabled"]},
    {"site": "Connaught Place Parking Study", "city": "Delhi", "cc": "IND",
     "client": "NDMC", "spaces": 200, "zones": ["Zone P1", "Zone P2", "Basement"]},
    {"site": "NCP Car Park — Victoria", "city": "London", "cc": "UK",
     "client": "Westminster City Council", "spaces": 150, "zones": ["Level 1", "Level 2", "Level 3"]},
    {"site": "Fortitude Valley Entertainment Precinct", "city": "Brisbane", "cc": "AUS",
     "client": "Brisbane City Council", "spaces": 95, "zones": ["Zone A", "Zone B — Loading"]},
]

_MAKES = ["Toyota", "Ford", "Holden", "Mitsubishi", "Mazda", "Hyundai", "Nissan", "Subaru",
          "BMW", "Mercedes", "VW", "Honda", "Kia", "Audi", "Lexus"]
_COLOURS = ["White", "Silver", "Black", "Grey", "Blue", "Red", "Green", "Orange"]
_SPACE_TYPES = {"Zone A — 2P": "standard", "Zone B — 1P": "standard", "Zone C — Loading": "loading",
                "1P Mon–Sat": "standard", "2P Mon–Sat": "standard", "Disabled": "disabled",
                "Zone P1": "standard", "Zone P2": "permit", "Basement": "standard",
                "Level 1": "standard", "Level 2": "standard", "Level 3": "motorcycle",
                "Zone A": "standard", "Zone B — Loading": "loading"}

def _seed_parking(db, study_id, base_date, total_spaces, zones):
    # 3 survey days, observations every 30 min 07:00–20:00
    records = []
    for day_offset in range(3):
        survey_dt = datetime.strptime(base_date, "%Y-%m-%d") + timedelta(days=day_offset)
        day_str   = survey_dt.strftime("%Y-%m-%d")
        for hour in range(7, 20):
            for minute in [0, 30]:
                # occupancy varies by hour
                base_occ = 0.35 + 0.5 * abs(1 - abs(hour - 12) / 5)
                base_occ = min(0.97, base_occ)
                for space_num in range(1, total_spaces + 1):
                    zone = zones[(space_num - 1) % len(zones)]
                    s_type = _SPACE_TYPES.get(zone, "standard")
                    occupied = random.random() < base_occ
                    plate = None; desc = None; dur = None; compliant = True
                    if occupied:
                        plate = f"{''.join(random.choices('ABCDEFGHJKLMNPRSTUVWXYZ', k=3))}{random.randint(100,999)}"
                        desc  = f"{random.choice(_COLOURS)} {random.choice(_MAKES)}"
                        dur   = random.randint(5, 180)
                        limit = 60 if "1P" in zone else 120 if "2P" in zone else 30 if "Loading" in zone else 240
                        compliant = dur <= limit
                    records.append(ParkingObservation(
                        id=_uid(), study_id=study_id,
                        space_id=f"{zone[:3].upper()}-{space_num:03d}",
                        space_type=s_type, bay_zone=zone,
                        observed_at=f"{day_str}T{hour:02d}:{minute:02d}:00",
                        is_occupied=occupied,
                        plate_number=plate, vehicle_description=desc,
                        duration_minutes=dur, is_compliant=compliant,
                    ))
    db.bulk_save_objects(records)


# ── Main seed function ───────────────────────────────────────────────────────

def seed_traffic_studies(db):
    if db.query(TrafficStudy).count() > 0:
        return

    base_dates = ["2026-03-15", "2026-03-22", "2026-04-05", "2026-04-12", "2026-04-19"]

    # TMC
    for i, s in enumerate(TMC_STUDIES):
        sid = _uid()
        study = TrafficStudy(
            id=sid, study_type=StudyType.TMC, study_ref=_ref("TMC"),
            site_name=s["site"], city=s["city"], country_code=s["cc"],
            survey_date=base_dates[i % len(base_dates)], client=s["client"],
            status=StudyStatus.COMPLETE,
            notes="AM peak 07:00–09:00 and PM peak 16:00–18:00 surveyed. 15-minute intervals.",
        )
        db.add(study); db.flush()
        _seed_tmc(db, sid, base_dates[i % len(base_dates)])

    # Queue
    for i, s in enumerate(QUEUE_STUDIES):
        sid = _uid()
        study = TrafficStudy(
            id=sid, study_type=StudyType.QUEUE, study_ref=_ref("QUE"),
            site_name=s["site"], city=s["city"], country_code=s["cc"],
            survey_date=base_dates[i % len(base_dates)], client=s["client"],
            status=StudyStatus.COMPLETE,
            notes="Queue measured from stop line. Maximum and average queue per 15-min interval per approach.",
        )
        db.add(study); db.flush()
        _seed_queue(db, sid, base_dates[i % len(base_dates)])

    # Pedestrian
    for i, s in enumerate(PED_STUDIES):
        sid = _uid()
        study = TrafficStudy(
            id=sid, study_type=StudyType.PEDESTRIAN, study_ref=_ref("PED"),
            site_name=s["site"], city=s["city"], country_code=s["cc"],
            survey_date=base_dates[i % len(base_dates)], client=s["client"],
            status=StudyStatus.COMPLETE,
            notes="Manual counts supplemented with video review. All crossing directions captured at 15-min intervals.",
        )
        db.add(study); db.flush()
        _seed_pedestrian(db, sid, base_dates[i % len(base_dates)])

    # ANPR OD
    for i, s in enumerate(ANPR_STUDIES):
        sid = _uid()
        study = TrafficStudy(
            id=sid, study_type=StudyType.ANPR_OD, study_ref=_ref("ANPR"),
            site_name=s["site"], city=s["city"], country_code=s["cc"],
            survey_date=base_dates[i % len(base_dates)], client=s["client"],
            status=StudyStatus.COMPLETE,
            notes=f"ANPR cameras at {len(s['sites'])} sites. Plates matched for OD and journey time analysis.",
        )
        db.add(study); db.flush()
        _seed_anpr(db, sid, base_dates[i % len(base_dates)], s["sites"])

    # Parking
    for i, s in enumerate(PARKING_STUDIES):
        sid = _uid()
        study = TrafficStudy(
            id=sid, study_type=StudyType.PARKING, study_ref=_ref("PKG"),
            site_name=s["site"], city=s["city"], country_code=s["cc"],
            survey_date=base_dates[i % len(base_dates)],
            survey_end=(datetime.strptime(base_dates[i % len(base_dates)], "%Y-%m-%d") + timedelta(days=2)).strftime("%Y-%m-%d"),
            client=s["client"], status=StudyStatus.COMPLETE,
            notes=f"3-day survey. {s['spaces']} spaces across {len(s['zones'])} zones. Observations every 30 minutes.",
        )
        db.add(study); db.flush()
        _seed_parking(db, sid, base_dates[i % len(base_dates)], s["spaces"], s["zones"])

    db.commit()
    print(f"[seed] Traffic studies seeded: {db.query(TrafficStudy).count()} studies")
