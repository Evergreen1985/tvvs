from pydantic import BaseModel, Field, computed_field
from typing import Optional, Any
from datetime import datetime
from app.models.db_models import CaseStatus, InputType

REVIEW_STATUSES = {CaseStatus.HUMAN_QUEUE, CaseStatus.HARD_BLOCKED, CaseStatus.SOFT_FLAGGED}


class ValidationCaseCreate(BaseModel):
    country_code: Optional[str] = None
    structured_data: Optional[dict] = None


class ValidationCaseResponse(BaseModel):
    # Core identity
    id: str
    case_number: str
    input_type: InputType
    country_code: Optional[str]
    status: CaseStatus

    # Input metadata
    original_filename: Optional[str]
    location: Optional[str]

    # Extracted vehicle data
    detected_plate: Optional[str]
    detected_make: Optional[str]
    detected_model: Optional[str]
    detected_color: Optional[str]
    detected_vehicle_type: Optional[str]
    extracted_fields: Optional[dict]

    # Confidence scores
    score_lpr: Optional[float]
    score_doc_parse: Optional[float]
    score_cross_ref: Optional[float]
    score_visual: Optional[float]
    confidence_score: Optional[float]

    # Validation detail
    validation_layers: Optional[dict]
    flags: Optional[list]
    decision_reason: Optional[str]
    reasoning_summary: Optional[str]

    # Duplicate detection
    is_duplicate: Optional[bool]
    duplicate_of: Optional[str]

    # Operational
    processing_time_ms: Optional[int]
    notes: Optional[str]
    created_at: datetime

    @computed_field
    @property
    def manual_review_required(self) -> bool:
        return self.status in REVIEW_STATUSES

    @computed_field
    @property
    def vehicle_number(self) -> Optional[str]:
        return self.detected_plate

    @computed_field
    @property
    def vehicle_type(self) -> Optional[str]:
        return self.detected_vehicle_type

    @computed_field
    @property
    def anomalies_detected(self) -> list:
        return self.flags or []

    @computed_field
    @property
    def validation_status(self) -> str:
        return self.status.value if self.status else "unknown"

    class Config:
        from_attributes = True


class ReviewDecision(BaseModel):
    decision: str = Field(..., pattern="^(approved|rejected|escalated)$")
    reason_code: str
    notes: Optional[str] = None
    reviewer: str = "reviewer_1"


class ReviewQueueResponse(BaseModel):
    id: str
    case_id: str
    priority: int
    assigned_reviewer: Optional[str]
    sla_deadline: Optional[datetime]
    is_resolved: bool
    created_at: datetime
    case: Optional[ValidationCaseResponse] = None

    class Config:
        from_attributes = True


class AnalyticsSummary(BaseModel):
    total_cases: int
    auto_approved: int
    soft_flagged: int
    human_queue: int
    hard_blocked: int
    reviewed_approved: int
    reviewed_rejected: int
    avg_confidence: float
    auto_approve_rate: float
    avg_processing_time_ms: float
    cases_by_country: dict
    cases_by_input_type: dict
    accuracy_by_country: dict


class LeadResponse(BaseModel):
    id: str
    name: str
    title: str
    organization: str
    org_type: str
    country: str
    email: Optional[str]
    linkedin_url: Optional[str]
    phone: Optional[str]
    source: str
    source_url: Optional[str]
    fit_score: int
    intent_score: int
    total_score: int
    priority: str
    hook: str
    budget_signal: Optional[str]
    trigger_event: Optional[str]
    status: str
    notes: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True
