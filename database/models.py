"""All 15 SQLAlchemy ORM models for NIDAAN."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.session import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Role(Base):
    """RBAC Role (Administrator, Department Official, Analyst)."""

    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    users: Mapped[list[User]] = relationship(back_populates="role")


class User(Base):
    """Platform user account (no citizen PII)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False
    )
    email: Mapped[str] = mapped_column(
        String(128), unique=True, index=True, nullable=False
    )
    full_name: Mapped[str] = mapped_column(String(128), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"), nullable=False)
    department: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    language_pref: Mapped[str] = mapped_column(String(8), default="en")
    failed_login_attempts: Mapped[int] = mapped_column(Integer, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )

    role: Mapped[Role] = relationship(back_populates="users")


class Department(Base):
    """Government department participating in grievance redressal."""

    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class District(Base):
    """Synthetic/target district metadata with verified centroid coordinates."""

    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    state: Mapped[str] = mapped_column(String(64), default="Madhya Pradesh")
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    population: Mapped[int] = mapped_column(Integer, default=100000)
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class Complaint(Base):
    """De-identified complaint record (deliberately no officer-name column)."""

    __tablename__ = "complaints"
    __table_args__ = (
        Index("ix_complaints_dept_dist", "department", "district"),
        Index("ix_complaints_ward_cat", "ward", "service_category"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    complaint_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), index=True, nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    district: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    ward: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    department: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    service_category: Mapped[str] = mapped_column(
        String(64), index=True, nullable=False
    )
    text: Mapped[str] = mapped_column(Text, nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="en")
    complainant_hash: Mapped[str] = mapped_column(
        String(128), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="OPEN")
    closure_type: Mapped[str] = mapped_column(String(32), default="PENDING")
    closure_remark: Mapped[str] = mapped_column(Text, default="")
    reopened: Mapped[bool] = mapped_column(Boolean, default=False)
    action_type: Mapped[str] = mapped_column(String(32), default="NONE")
    escalation_level: Mapped[str] = mapped_column(String(8), default="L1")
    is_synthetic: Mapped[bool] = mapped_column(Boolean, default=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class IssueCaseModel(Base):
    """Cluster of related complaints forming an Issue Case."""

    __tablename__ = "issue_cases"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    district: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    ward: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    department: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    service_category: Mapped[str] = mapped_column(String(64), nullable=False)
    complaint_count: Mapped[int] = mapped_column(Integer, default=0)
    distinct_complainants: Mapped[int] = mapped_column(Integer, default=0)
    boomerang_count: Mapped[int] = mapped_column(Integer, default=0)
    priority_score: Mapped[float] = mapped_column(Float, default=0.0)
    priority_label: Mapped[str] = mapped_column(String(16), default="Medium")
    status: Mapped[str] = mapped_column(String(32), default="Under Investigation")
    symptom_loop: Mapped[bool] = mapped_column(Boolean, default=False)
    why_text: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class IssueCaseRelationship(Base):
    """Many-to-many link between Issue Cases and Complaints."""

    __tablename__ = "issue_case_relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    complaint_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    similarity_score: Mapped[float] = mapped_column(Float, default=1.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class RootCausePrediction(Base):
    """AI-assisted Root Cause hypothesis for an Issue Case."""

    __tablename__ = "root_cause_predictions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    predicted_cause: Mapped[str] = mapped_column(String(64), nullable=False)
    verified_cause: Mapped[str | None] = mapped_column(String(64), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.0)
    verification_status: Mapped[str] = mapped_column(
        String(32), default="AI Hypothesis"
    )
    evidence_summary: Mapped[str] = mapped_column(Text, default="")
    recommended_action: Mapped[str] = mapped_column(Text, default="")
    action_type: Mapped[str] = mapped_column(String(32), default="ESCALATION")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class RootCauseFeedback(Base):
    """Human verification decision on a Root Cause Prediction."""

    __tablename__ = "root_cause_feedback"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    issue_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    decision: Mapped[str] = mapped_column(String(32), nullable=False)
    modified_cause: Mapped[str | None] = mapped_column(String(64), nullable=True)
    comments: Mapped[str] = mapped_column(Text, default="")
    reviewer_username: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class RepeatComplaintRelationship(Base):
    """Links an original resolved complaint to a subsequent boomerang/repeat complaint."""

    __tablename__ = "repeat_complaint_relationships"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    original_complaint_id: Mapped[str] = mapped_column(
        String(64), index=True, nullable=False
    )
    repeat_complaint_id: Mapped[str] = mapped_column(
        String(64), index=True, nullable=False
    )
    ward: Mapped[str] = mapped_column(String(64), nullable=False)
    service_category: Mapped[str] = mapped_column(String(64), nullable=False)
    days_after_closure: Mapped[int] = mapped_column(Integer, default=0)
    similarity: Mapped[float] = mapped_column(Float, default=0.0)
    is_boomerang: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class ClosureIntegrityRecord(Base):
    """Office/process-level Closure Integrity Score (k-anonymised, no officer ratings)."""

    __tablename__ = "closure_integrity_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    department: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    unit_name: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    total_closed: Mapped[int] = mapped_column(Integer, default=0)
    suppressed: Mapped[bool] = mapped_column(Boolean, default=False)
    cis_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    band: Mapped[str | None] = mapped_column(String(32), nullable=True)
    boomerang_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    force_closure_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    template_remark_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    mismatch_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    explanation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class AlertModel(Base):
    """EWMA early warning alert or Escalation Radar signal."""

    __tablename__ = "alerts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), default="High")
    location: Mapped[str] = mapped_column(String(128), nullable=False)
    department: Mapped[str] = mapped_column(String(128), nullable=False)
    service_category: Mapped[str] = mapped_column(String(64), nullable=False)
    complaint_increase_pct: Mapped[float] = mapped_column(Float, default=0.0)
    related_issue_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="Active")
    acknowledged_by: Mapped[str | None] = mapped_column(String(128), nullable=True)
    detection_date: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class InterventionModel(Base):
    """Preventive intervention tracked from recommendation to completion."""

    __tablename__ = "interventions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    intervention_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    related_issue_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    root_cause: Mapped[str] = mapped_column(String(64), default="ASSET_FAILURE")
    recommended_action: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[str] = mapped_column(String(128), nullable=False)
    ward: Mapped[str] = mapped_column(String(64), nullable=False)
    control_ward: Mapped[str] = mapped_column(String(64), default="SYN-W13")
    service_category: Mapped[str] = mapped_column(String(64), default="water")
    start_date: Mapped[str] = mapped_column(String(32), nullable=False)
    expected_completion: Mapped[str] = mapped_column(String(32), default="")
    actual_completion: Mapped[str | None] = mapped_column(String(32), nullable=True)
    progress_pct: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="Pending Approval")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class ImpactMeasurement(Base):
    """Before/after & Difference-in-Differences impact verification record."""

    __tablename__ = "impact_measurements"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    intervention_id: Mapped[str] = mapped_column(
        String(64), unique=True, index=True, nullable=False
    )
    pre_treated: Mapped[int] = mapped_column(Integer, default=0)
    post_treated: Mapped[int] = mapped_column(Integer, default=0)
    pre_control: Mapped[int] = mapped_column(Integer, default=0)
    post_control: Mapped[int] = mapped_column(Integer, default=0)
    did_change: Mapped[int] = mapped_column(Integer, default=0)
    repeat_reduction_pct: Mapped[float] = mapped_column(Float, default=0.0)
    caveat_label: Mapped[str] = mapped_column(
        String(128), default="Indicative observed change — not causal proof"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class AuditLogModel(Base):
    """Append-only PII-free audit trail."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor_username: Mapped[str] = mapped_column(String(128), default="system")
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    module: Mapped[str] = mapped_column(String(64), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), default="")
    changes_summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )


class DatasetUpload(Base):
    """Tracks CSV/Excel dataset uploads and processing status."""

    __tablename__ = "dataset_uploads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    uploaded_by: Mapped[str] = mapped_column(String(128), nullable=False)
    total_rows: Mapped[int] = mapped_column(Integer, default=0)
    processed_rows: Mapped[int] = mapped_column(Integer, default=0)
    failed_rows: Mapped[int] = mapped_column(Integer, default=0)
    pii_redactions: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="Completed")
    error_summary: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
