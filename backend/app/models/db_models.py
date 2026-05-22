from sqlalchemy import Column, String, Float, Integer, DateTime, Text, Boolean, JSON, Enum as SAEnum
from sqlalchemy.sql import func
import uuid
import enum
from app.database import Base


def gen_uuid():
    return str(uuid.uuid4())


class CaseStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    AUTO_APPROVED = "auto_approved"
    SOFT_FLAGGED = "soft_flagged"
    HUMAN_QUEUE = "human_queue"
    HARD_BLOCKED = "hard_blocked"
    REVIEWED_APPROVED = "reviewed_approved"
    REVIEWED_REJECTED = "reviewed_rejected"


class InputType(str, enum.Enum):
    IMAGE = "image"
    VIDEO_FRAME = "video_frame"
    PDF = "pdf"
    STRUCTURED = "structured"


class ValidationCase(Base):
    __tablename__ = "validation_cases"

    id = Column(String, primary_key=True, default=gen_uuid)
    case_number = Column(String, unique=True, nullable=False)
    input_type = Column(SAEnum(InputType), nullable=False)
    country_code = Column(String(3), nullable=True)
    status = Column(SAEnum(CaseStatus), default=CaseStatus.PENDING)

    file_path = Column(String, nullable=True)
    original_filename = Column(String, nullable=True)
    structured_data = Column(JSON, nullable=True)

    detected_plate = Column(String, nullable=True)
    detected_make = Column(String, nullable=True)
    detected_model = Column(String, nullable=True)
    detected_color = Column(String, nullable=True)
    detected_vehicle_type = Column(String, nullable=True)

    extracted_fields = Column(JSON, nullable=True)

    score_lpr = Column(Float, nullable=True)
    score_doc_parse = Column(Float, nullable=True)
    score_cross_ref = Column(Float, nullable=True)
    score_visual = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=True)

    validation_layers = Column(JSON, nullable=True)
    flags = Column(JSON, nullable=True)
    decision_reason = Column(Text, nullable=True)

    processing_time_ms = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    reasoning_summary = Column(Text, nullable=True)
    location = Column(String, nullable=True)
    is_duplicate = Column(Boolean, default=False)
    duplicate_of = Column(String, nullable=True)
    submitted_by = Column(String, nullable=True)   # user ID who submitted
    client_org = Column(String, nullable=True)      # client organisation tag
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())


class ReviewQueue(Base):
    __tablename__ = "review_queue"

    id = Column(String, primary_key=True, default=gen_uuid)
    case_id = Column(String, nullable=False)
    priority = Column(Integer, default=5)
    assigned_reviewer = Column(String, nullable=True)
    sla_deadline = Column(DateTime(timezone=True), nullable=True)
    reviewer_decision = Column(String, nullable=True)
    reviewer_reason_code = Column(String, nullable=True)
    reviewer_notes = Column(Text, nullable=True)
    reviewed_at = Column(DateTime(timezone=True), nullable=True)
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(String, primary_key=True, default=gen_uuid)
    case_id = Column(String, nullable=False)
    action = Column(String, nullable=False)
    actor = Column(String, default="system")
    details = Column(JSON, nullable=True)
    timestamp = Column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=gen_uuid)
    email = Column(String, unique=True, nullable=False)
    full_name = Column(String, nullable=False)
    role = Column(String, default="analyst")  # founder | product_owner | product_admin | admin | reviewer | analyst | client
    product = Column(String, nullable=True)      # tvvs | edu | ivas — required for product_owner / product_admin
    client_org = Column(String, nullable=True)   # populated for client-role users
    hashed_password = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Lead(Base):
    __tablename__ = "leads"

    id = Column(String, primary_key=True, default=gen_uuid)
    name = Column(String, nullable=False)
    title = Column(String, nullable=False)
    organization = Column(String, nullable=False)
    org_type = Column(String, nullable=False)
    country = Column(String, nullable=False)
    email = Column(String, nullable=True)
    linkedin_url = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    source = Column(String, nullable=False)
    source_url = Column(String, nullable=True)
    fit_score = Column(Integer, nullable=False)
    intent_score = Column(Integer, nullable=False)
    total_score = Column(Integer, nullable=False)
    priority = Column(String, nullable=False)
    hook = Column(Text, nullable=False)
    budget_signal = Column(String, nullable=True)
    trigger_event = Column(Text, nullable=True)
    status = Column(String, default="new")
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


# ── Traffic Studies ──────────────────────────────────────────────────────────

class FeedbackLabel(Base):
    __tablename__ = "feedback_labels"

    id               = Column(String, primary_key=True, default=gen_uuid)
    case_id          = Column(String, nullable=False)
    is_correct       = Column(Boolean, nullable=False)
    ai_decision      = Column(String, nullable=True)
    correct_decision = Column(String, nullable=True)
    label_notes      = Column(Text, nullable=True)
    labeled_by       = Column(String, nullable=False)
    created_at       = Column(DateTime(timezone=True), server_default=func.now())


class StudyType(str, enum.Enum):
    TMC        = "tmc"
    QUEUE      = "queue"
    PEDESTRIAN = "pedestrian"
    ANPR_OD    = "anpr_od"
    PARKING    = "parking"


class StudyStatus(str, enum.Enum):
    PLANNED     = "planned"
    IN_PROGRESS = "in_progress"
    COMPLETE    = "complete"
    ARCHIVED    = "archived"


class TrafficStudy(Base):
    __tablename__ = "traffic_studies"
    id           = Column(String, primary_key=True, default=gen_uuid)
    study_type   = Column(SAEnum(StudyType), nullable=False)
    study_ref    = Column(String, unique=True, nullable=False)
    site_name    = Column(String, nullable=False)
    location     = Column(String, nullable=True)
    city         = Column(String, nullable=True)
    country_code = Column(String(3), nullable=True)
    survey_date  = Column(String, nullable=False)
    survey_end   = Column(String, nullable=True)
    client       = Column(String, nullable=True)
    status       = Column(SAEnum(StudyStatus), default=StudyStatus.COMPLETE)
    notes        = Column(Text, nullable=True)
    created_at   = Column(DateTime(timezone=True), server_default=func.now())


class TMCRecord(Base):
    __tablename__ = "tmc_records"
    id             = Column(String, primary_key=True, default=gen_uuid)
    study_id       = Column(String, nullable=False)
    interval_start = Column(String, nullable=False)
    approach       = Column(String, nullable=False)   # N | S | E | W
    movement       = Column(String, nullable=False)   # L | T | R | U
    vehicle_class  = Column(String, nullable=False)   # car | lgv | hgv | bus | motorcycle | cyclist
    count          = Column(Integer, default=0)


class QueueRecord(Base):
    __tablename__ = "queue_records"
    id             = Column(String, primary_key=True, default=gen_uuid)
    study_id       = Column(String, nullable=False)
    interval_start = Column(String, nullable=False)
    approach       = Column(String, nullable=False)
    max_queue_m    = Column(Float, nullable=True)
    avg_queue_m    = Column(Float, nullable=True)
    max_vehicles   = Column(Integer, nullable=True)
    avg_vehicles   = Column(Float, nullable=True)
    cycle_count    = Column(Integer, nullable=True)


class PedestrianRecord(Base):
    __tablename__ = "pedestrian_records"
    id               = Column(String, primary_key=True, default=gen_uuid)
    study_id         = Column(String, nullable=False)
    interval_start   = Column(String, nullable=False)
    crossing_point   = Column(String, nullable=False)
    direction        = Column(String, nullable=False)
    pedestrian_count = Column(Integer, default=0)
    cyclist_count    = Column(Integer, default=0)
    user_class       = Column(String, nullable=True)


class ANPRCapture(Base):
    __tablename__ = "anpr_captures"
    id             = Column(String, primary_key=True, default=gen_uuid)
    study_id       = Column(String, nullable=False)
    site_id        = Column(String, nullable=False)
    site_name      = Column(String, nullable=True)
    plate_number   = Column(String, nullable=False)
    vehicle_class  = Column(String, nullable=True)
    captured_at    = Column(String, nullable=False)
    lane           = Column(String, nullable=True)
    direction      = Column(String, nullable=True)
    speed_kmh      = Column(Float, nullable=True)
    journey_time_s = Column(Integer, nullable=True)
    matched_site   = Column(String, nullable=True)
    image_path     = Column(String, nullable=True)   # path to ANPR camera capture image


class ParkingObservation(Base):
    __tablename__ = "parking_observations"
    id                  = Column(String, primary_key=True, default=gen_uuid)
    study_id            = Column(String, nullable=False)
    space_id            = Column(String, nullable=False)
    space_type          = Column(String, default="standard")
    observed_at         = Column(String, nullable=False)
    is_occupied         = Column(Boolean, default=False)
    plate_number        = Column(String, nullable=True)
    vehicle_description = Column(String, nullable=True)
    duration_minutes    = Column(Integer, nullable=True)
    is_compliant        = Column(Boolean, default=True)
    bay_zone            = Column(String, nullable=True)


class CaseDocument(Base):
    __tablename__ = "case_documents"
    id                = Column(String, primary_key=True, default=gen_uuid)
    case_id           = Column(String, nullable=False, index=True)
    doc_type          = Column(String, default="evidence")  # evidence | screenshot | permit | report | other
    original_filename = Column(String, nullable=False)
    file_path         = Column(String, nullable=False)
    file_size_bytes   = Column(Integer, nullable=True)
    mime_type         = Column(String, nullable=True)
    description       = Column(Text, nullable=True)
    uploaded_by       = Column(String, nullable=False)
    created_at        = Column(DateTime(timezone=True), server_default=func.now())


class ModelConfig(Base):
    """Per-stage AI model selection — one row per pipeline stage."""
    __tablename__ = "model_configs"
    id            = Column(String, primary_key=True, default=gen_uuid)
    stage         = Column(String, nullable=False, unique=True)  # enhancement|vehicle_detection|plate_ocr|llm_reasoning
    provider      = Column(String, nullable=False)               # e.g. opencv, yolov8, easyocr, claude …
    model_variant = Column(String, nullable=True)                # e.g. yolov8n, claude-sonnet-4-6
    api_key       = Column(String, nullable=True)                # primary API key (stored; mask in responses)
    api_secret    = Column(String, nullable=True)                # secondary secret (AWS secret key)
    api_endpoint  = Column(String, nullable=True)                # region/endpoint override
    is_paid       = Column(Boolean, default=False)
    enabled       = Column(Boolean, default=True)
    updated_by    = Column(String, nullable=True)
    updated_at    = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class LocationRoute(Base):
    __tablename__ = "location_routes"
    id                = Column(String, primary_key=True, default=gen_uuid)
    origin            = Column(String, nullable=False)
    destination       = Column(String, nullable=False)
    distance_km       = Column(Float, nullable=False)
    speed_limit_kmh   = Column(Integer, nullable=True)
    max_realistic_kmh = Column(Integer, nullable=False)
    country_code      = Column(String(3), nullable=True)
    corridor_type     = Column(String(20), nullable=True)  # urban | highway | rural
    created_at        = Column(DateTime(timezone=True), server_default=func.now())


# ── Demo Booking ─────────────────────────────────────────────────────────────

class DemoServiceType(str, enum.Enum):
    VEHICLE_VALIDATION = "vehicle_validation"
    TRAFFIC_STUDIES    = "traffic_studies"
    ANALYTICS          = "analytics"
    FULL_SUITE         = "full_suite"


class DemoStatus(str, enum.Enum):
    PENDING   = "pending"
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    ANALYZED  = "analyzed"
    CANCELLED = "cancelled"


class DemoRequest(Base):
    __tablename__ = "demo_requests"

    id                = Column(String, primary_key=True, default=gen_uuid)
    name              = Column(String, nullable=False)
    email             = Column(String, nullable=False)
    organization      = Column(String, nullable=False)
    phone             = Column(String, nullable=True)
    service_type      = Column(SAEnum(DemoServiceType), nullable=False)
    preferred_date    = Column(String, nullable=False)   # YYYY-MM-DD
    preferred_time    = Column(String, nullable=False)   # HH:MM (24h)
    timezone          = Column(String, default="UTC")
    message           = Column(Text, nullable=True)

    status            = Column(SAEnum(DemoStatus), default=DemoStatus.PENDING)
    meet_link         = Column(String, nullable=True)
    calendar_event_id = Column(String, nullable=True)
    ppt_path          = Column(String, nullable=True)

    transcript        = Column(Text, nullable=True)
    ai_analysis       = Column(JSON, nullable=True)

    created_at        = Column(DateTime(timezone=True), server_default=func.now())
    updated_at        = Column(DateTime(timezone=True), onupdate=func.now(), server_default=func.now())
