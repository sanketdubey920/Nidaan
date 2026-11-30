"""Pydantic schemas and domain enums for NIDAAN."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from app.config import MAX_ID_LENGTH, MAX_REASON_LENGTH, MAX_TEXT_LENGTH


class ClosureType(str, Enum):
    """Supported grievance closure states."""

    RESOLVED = "RESOLVED"
    FORCE_CLOSED = "FORCE_CLOSED"
    REJECTED_INELIGIBLE = "REJECTED_INELIGIBLE"
    PENDING = "PENDING"


class ActionType(str, Enum):
    """Action types recorded on grievances or recommendations."""

    TEMPORARY_RELIEF = "TEMPORARY_RELIEF"
    ROOT_REPAIR = "ROOT_REPAIR"
    INFORMATION = "INFORMATION"
    ESCALATION = "ESCALATION"
    NONE = "NONE"


class CauseType(str, Enum):
    """Six-type service-delivery root-cause taxonomy."""

    ASSET_FAILURE = "ASSET_FAILURE"
    CAPACITY_GAP = "CAPACITY_GAP"
    PROCESS_GAP = "PROCESS_GAP"
    STAFF_RESOURCE = "STAFF_RESOURCE"
    INFORMATION_GAP = "INFORMATION_GAP"
    POLICY_GAP = "POLICY_GAP"


class FeedbackDecision(str, Enum):
    """Officer feedback choices."""

    ACCEPT = "ACCEPT"
    REJECT = "REJECT"


class RedactionResult(BaseModel):
    """Output of PII redaction without exposing raw removed values."""

    redacted_text: str
    counts_by_type: dict[str, int]
    total_redactions: int


class ComplaintRecord(BaseModel):
    """De-identified complaint record (deliberately no officer-name field)."""

    complaint_id: str = Field(..., max_length=MAX_ID_LENGTH)
    created_at: datetime
    closed_at: datetime | None = None
    district: str = Field(..., max_length=MAX_ID_LENGTH)
    ward: str = Field(..., max_length=MAX_ID_LENGTH)
    department: str = Field(..., max_length=128)
    service_category: str = Field(..., max_length=64)
    text: str = Field(..., max_length=MAX_TEXT_LENGTH)
    language: str = Field(..., max_length=16)
    complainant_hash: str = Field(..., max_length=128)
    status: str = Field(..., max_length=32)
    closure_type: ClosureType
    closure_remark: str = Field(default="", max_length=MAX_TEXT_LENGTH)
    reopened: bool = False
    action_type: ActionType = ActionType.NONE
    escalation_level: str = Field(default="L1", max_length=8)


class PriorityBreakdown(BaseModel):
    """Transparent four-factor priority calculation."""

    distinct_complainants_factor: float
    boomerang_factor: float
    criticality: int
    age_factor: float
    total_score: float


class CausePrediction(BaseModel):
    """Root-cause classification with confidence and playbook recommendation."""

    cause_type: CauseType
    action_type: ActionType
    confidence: float
    low_confidence: bool
    verification_note: str
    recommended_action: str
    verify_checklist: list[str]
    closure_explanation_template: str | None = None
    rationale: str


class IssueCase(BaseModel):
    """Cluster of related complaints forming an actionable Issue Case."""

    case_id: str
    district: str
    ward: str
    department: str
    service_category: str
    concept_tags: list[str]
    complaint_count: int
    distinct_complainants: int
    duplicate_count: int
    boomerang_count: int
    span_days: int
    age_days: float
    symptom_loop: bool
    priority: PriorityBreakdown
    cause: CausePrediction
    evidence_ids: list[str]
    evidence_snippets: list[str]
    why_text: str
    first_seen: datetime
    last_seen: datetime


class IntegrityUnitScore(BaseModel):
    """Office/process-level Closure Integrity Score with k-anonymity guard."""

    department: str
    unit_name: str
    total_closed: int
    suppressed: bool
    suppression_reason: str | None = None
    cis_score: float | None = None
    band: str | None = None
    boomerang_rate: float | None = None
    force_closure_rate: float | None = None
    template_remark_rate: float | None = None
    mismatch_rate: float | None = None
    process_label: str = "Process/office-level signal only — never a rating of a person"


class BurstAlert(BaseModel):
    """EWMA burst alert for a ward and service."""

    ward: str
    district: str
    service_category: str
    alert_date: str
    count: int
    z_score: float
    seasonality_factor: float
    explanation: str


class EscalationCandidate(BaseModel):
    """Multi-ward policy-gap escalation radar candidate."""

    concept_tag: str
    service_category: str
    ward_count: int
    wards: list[str]
    l1_l2_closed_share: float
    complaint_count: int
    explanation: str


class CrossDeptHint(BaseModel):
    """Lagged cross-department correlation hint (always labelled hypothesis)."""

    ward: str
    source_department: str
    target_department: str
    lag_days: int
    correlation: float
    days_observed: int
    label: str = "Hypothesis only — requires field verification"
    explanation: str


class SilentArea(BaseModel):
    """Ward with unusually low complaints per 1,000 residents."""

    ward: str
    district: str
    population: int
    complaint_count: int
    complaints_per_1k: float
    peer_median_per_1k: float
    explanation: str


class FeedbackRequest(BaseModel):
    """Officer Accept/Reject feedback payload."""

    decision: FeedbackDecision
    reason: str = Field(..., min_length=3, max_length=MAX_REASON_LENGTH)
    action_completed: bool = False


class FeedbackEntry(BaseModel):
    """Stored feedback record."""

    case_id: str
    decision: FeedbackDecision
    reason: str
    action_completed: bool
    timestamp: str


class InterventionRequest(BaseModel):
    """Logged preventive intervention payload."""

    ward: str = Field(..., min_length=2, max_length=MAX_ID_LENGTH)
    control_ward: str = Field(..., min_length=2, max_length=MAX_ID_LENGTH)
    service_category: str = Field(..., min_length=2, max_length=64)
    intervention_date: str = Field(..., min_length=10, max_length=10)
    description: str = Field(..., min_length=5, max_length=MAX_REASON_LENGTH)


class ImpactResult(BaseModel):
    """Difference-in-Differences impact estimate."""

    intervention_id: str
    ward: str
    control_ward: str
    service_category: str
    intervention_date: str
    description: str
    pre_treated: int
    post_treated: int
    pre_control: int
    post_control: int
    did_change: int
    label: str = "Indicative, not causal proof"


class IntakeCheckRequest(BaseModel):
    """New complaint intake check payload."""

    ward: str = Field(..., min_length=2, max_length=MAX_ID_LENGTH)
    service_category: str = Field(..., min_length=2, max_length=64)
    text: str = Field(..., min_length=5, max_length=MAX_TEXT_LENGTH)


class IntakeCheckResponse(BaseModel):
    """Intake check result linking to an open Issue Case when matched."""

    matched: bool
    case_id: str | None = None
    similarity: float | None = None
    message: str
    create_duplicate_ticket: bool = False


class ScorecardMetrics(BaseModel):
    """Five success measures with demo-data badge."""

    macro_f1: float
    acceptance_rate: float
    repeat_rate: float
    time_to_identify_lead_weeks: float
    action_closure_rate: float
    demo_data: bool = True
    definitions: dict[str, str]


class AuditEntry(BaseModel):
    """Append-only PII-free audit log entry."""

    timestamp: str
    event_type: str
    entity_id: str
    summary: str
