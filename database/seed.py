"""Idempotent database seeder for NIDAAN.

Populates roles, demo users, departments, synthetic districts, complaints,
and analytics outputs derived from core/ intelligence engines.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.auth_utils import hash_password
from app.engine import EngineState
from core.impact import compute_intervention_impact
from database.models import (
    AlertModel,
    AuditLogModel,
    ClosureIntegrityRecord,
    Complaint,
    DatasetUpload,
    Department,
    District,
    ImpactMeasurement,
    InterventionModel,
    IssueCaseModel,
    IssueCaseRelationship,
    RepeatComplaintRelationship,
    Role,
    RootCausePrediction,
    User,
)
from database.session import Base, engine

_PRIORITY_CRITICAL_MIN = 12.0
_PRIORITY_HIGH_MIN = 7.0
_PRIORITY_MEDIUM_MIN = 3.5
_BOOMERANG_WINDOW_DAYS = 30
_BURST_CRITICAL_Z = 5.0


def _priority_label(score: float) -> str:
    if score >= _PRIORITY_CRITICAL_MIN:
        return "Critical"
    if score >= _PRIORITY_HIGH_MIN:
        return "High"
    if score >= _PRIORITY_MEDIUM_MIN:
        return "Medium"
    return "Low"


def _seed_roles_and_users(db: Session) -> None:
    """Seed RBAC roles and default demo accounts if absent."""
    if db.query(Role).count() == 0:
        db.add_all(
            [
                Role(
                    name="Administrator",
                    description="Full platform & user governance access",
                ),
                Role(
                    name="Department Official",
                    description="Review Issue Cases, verify root causes, manage interventions",
                ),
                Role(
                    name="Analyst",
                    description="Read-only analytics, reports, and impact review",
                ),
            ]
        )
        db.flush()
    role_map = {r.name: r.id for r in db.query(Role).all()}

    if db.query(User).count() == 0:
        db.add_all(
            [
                User(
                    username="admin@nidaan.demo",
                    email="admin@nidaan.demo",
                    full_name="A. Sharma (Admin)",
                    password_hash=hash_password("NidaanAdmin!2026"),
                    role_id=role_map["Administrator"],
                    department="Public Service Management",
                ),
                User(
                    username="official@nidaan.demo",
                    email="official@nidaan.demo",
                    full_name="R. Verma (PHE Official)",
                    password_hash=hash_password("NidaanOfficial!2026"),
                    role_id=role_map["Department Official"],
                    department="Public Health Engineering",
                ),
                User(
                    username="analyst@nidaan.demo",
                    email="analyst@nidaan.demo",
                    full_name="P. Nair (Data Analyst)",
                    password_hash=hash_password("NidaanAnalyst!2026"),
                    role_id=role_map["Analyst"],
                    department="Analytics Cell",
                ),
            ]
        )


def _seed_taxonomy(db: Session) -> None:
    """Seed departments and synthetic Madhya Pradesh districts if empty."""
    if db.query(Department).count() == 0:
        db.add_all(
            [
                Department(name="Public Health Engineering", code="PHE"),
                Department(name="Energy", code="ENG"),
                Department(name="Urban Administration", code="UAD"),
            ]
        )

    if db.query(District).count() == 0:
        db.add_all(
            [
                District(
                    name="Synthetic District North",
                    latitude=26.2183,
                    longitude=78.1828,
                    population=240000,
                    is_synthetic=True,
                ),
                District(
                    name="Synthetic District South",
                    latitude=22.7196,
                    longitude=75.8577,
                    population=220000,
                    is_synthetic=True,
                ),
                District(
                    name="Synthetic District East",
                    latitude=23.1815,
                    longitude=79.9864,
                    population=210000,
                    is_synthetic=True,
                ),
                District(
                    name="Synthetic District West",
                    latitude=23.2599,
                    longitude=77.4126,
                    population=230000,
                    is_synthetic=True,
                ),
            ]
        )


def _seed_complaints_and_cases(db: Session, state: EngineState) -> None:
    """Seed de-identified complaints, Issue Cases, and repeat links."""
    if db.query(Complaint).count() == 0:
        for c in state.complaints:
            db.add(
                Complaint(
                    complaint_id=c.complaint_id,
                    created_at=c.created_at.replace(tzinfo=UTC),
                    closed_at=c.closed_at.replace(tzinfo=UTC) if c.closed_at else None,
                    district=c.district,
                    ward=c.ward,
                    department=c.department,
                    service_category=c.service_category,
                    text=c.text,
                    language=c.language,
                    complainant_hash=c.complainant_hash,
                    status=c.status,
                    closure_type=c.closure_type.value,
                    closure_remark=c.closure_remark,
                    reopened=c.reopened,
                    action_type=c.action_type.value,
                    escalation_level=c.escalation_level,
                    is_synthetic=True,
                )
            )

    if db.query(IssueCaseModel).count() == 0:
        for ic in state.cases:
            title = (
                f"{ic.service_category.title()} cluster in {ic.ward} "
                f"({', '.join(ic.concept_tags[:2]) or 'Recurring'})"
            )
            db.add(
                IssueCaseModel(
                    issue_id=ic.case_id,
                    title=title[:250],
                    district=ic.district,
                    ward=ic.ward,
                    department=ic.department,
                    service_category=ic.service_category,
                    complaint_count=ic.complaint_count,
                    distinct_complainants=ic.distinct_complainants,
                    boomerang_count=ic.boomerang_count,
                    priority_score=ic.priority.total_score,
                    priority_label=_priority_label(ic.priority.total_score),
                    status="Under Investigation",
                    symptom_loop=ic.symptom_loop,
                    why_text=ic.why_text,
                )
            )
            for cid in ic.evidence_ids:
                db.add(
                    IssueCaseRelationship(
                        issue_id=ic.case_id,
                        complaint_id=cid,
                        similarity_score=0.85,
                    )
                )
            db.add(
                RootCausePrediction(
                    issue_id=ic.case_id,
                    predicted_cause=ic.cause.cause_type.value,
                    confidence=ic.cause.confidence,
                    verification_status=(
                        "Insufficient Evidence"
                        if ic.cause.low_confidence
                        else "AI Hypothesis"
                    ),
                    evidence_summary=ic.cause.rationale,
                    recommended_action=ic.cause.recommended_action,
                    action_type=ic.cause.action_type.value,
                )
            )

    if db.query(RepeatComplaintRelationship).count() == 0:
        _seed_repeat_links(db, state)


def _seed_repeat_links(db: Session, state: EngineState) -> None:
    """Populate 30-day boomerang links between resolved and follow-up complaints."""
    resolved = [
        c
        for c in state.complaints
        if c.closure_type.value == "RESOLVED" and c.closed_at
    ]
    seen_pairs: set[tuple[str, str]] = set()
    for r_c in resolved[:150]:
        if r_c.closed_at is None:
            continue
        for follow in state.complaints:
            if (
                follow.complaint_id == r_c.complaint_id
                or follow.ward != r_c.ward
                or follow.service_category != r_c.service_category
            ):
                continue
            delta = (follow.created_at - r_c.closed_at).days
            pair = (r_c.complaint_id, follow.complaint_id)
            if 0 < delta <= _BOOMERANG_WINDOW_DAYS and pair not in seen_pairs:
                seen_pairs.add(pair)
                db.add(
                    RepeatComplaintRelationship(
                        original_complaint_id=r_c.complaint_id,
                        repeat_complaint_id=follow.complaint_id,
                        ward=r_c.ward,
                        service_category=r_c.service_category,
                        days_after_closure=delta,
                        similarity=0.75,
                        is_boomerang=True,
                    )
                )
                break


def _seed_integrity_and_alerts(db: Session, state: EngineState) -> None:
    """Seed office-level CIS records and EWMA / escalation alerts."""
    if db.query(ClosureIntegrityRecord).count() == 0:
        for u in state.integrity:
            db.add(
                ClosureIntegrityRecord(
                    department=u.department,
                    unit_name=u.unit_name,
                    total_closed=u.total_closed,
                    suppressed=u.suppressed,
                    cis_score=u.cis_score,
                    band=u.band,
                    boomerang_rate=u.boomerang_rate,
                    force_closure_rate=u.force_closure_rate,
                    template_remark_rate=u.template_remark_rate,
                    mismatch_rate=u.mismatch_rate,
                    explanation=u.suppression_reason or u.process_label,
                )
            )

    if db.query(AlertModel).count() == 0:
        for b in state.burst_alerts:
            db.add(
                AlertModel(
                    title=f"EWMA Burst in {b.ward} ({b.service_category})",
                    severity="Critical" if b.z_score >= _BURST_CRITICAL_Z else "High",
                    location=f"{b.ward}, {b.district}",
                    department="Public Health Engineering",
                    service_category=b.service_category,
                    complaint_increase_pct=round(b.z_score * 25.0, 1),
                    related_issue_id=state.cases[0].case_id if state.cases else None,
                    status="Active",
                    detection_date=b.alert_date,
                )
            )
        for esc in state.escalations[:3]:
            db.add(
                AlertModel(
                    title=f"Policy Escalation: {esc.concept_tag} ({esc.ward_count} wards)",
                    severity="High",
                    location=", ".join(esc.wards[:4]),
                    department="Urban Administration",
                    service_category=esc.service_category,
                    complaint_increase_pct=round(esc.l1_l2_closed_share * 100, 1),
                    status="Active",
                    detection_date=datetime.now(UTC).date().isoformat(),
                )
            )


def _seed_interventions_and_meta(db: Session, state: EngineState) -> None:
    """Seed interventions, DiD measurements, initial audit log, and upload entry."""
    if db.query(InterventionModel).count() == 0:
        for iv in state.interventions:
            is_water = iv["service_category"] == "water"
            db.add(
                InterventionModel(
                    intervention_id=iv["intervention_id"],
                    related_issue_id=state.cases[0].case_id if state.cases else None,
                    root_cause="ASSET_FAILURE" if is_water else "INFORMATION_GAP",
                    recommended_action=iv["description"],
                    department=(
                        "Public Health Engineering"
                        if is_water
                        else "Urban Administration"
                    ),
                    ward=iv["ward"],
                    control_ward=iv["control_ward"],
                    service_category=iv["service_category"],
                    start_date=iv["intervention_date"],
                    expected_completion="2026-09-15",
                    actual_completion="2026-09-10",
                    progress_pct=100,
                    status="Completed",
                )
            )
            imp = compute_intervention_impact(iv, state.complaints)
            red_pct = (
                round(
                    ((imp.pre_treated - imp.post_treated) / imp.pre_treated) * 100.0, 1
                )
                if imp.pre_treated > 0
                else 0.0
            )
            db.add(
                ImpactMeasurement(
                    intervention_id=iv["intervention_id"],
                    pre_treated=imp.pre_treated,
                    post_treated=imp.post_treated,
                    pre_control=imp.pre_control,
                    post_control=imp.post_control,
                    did_change=imp.did_change,
                    repeat_reduction_pct=red_pct,
                )
            )

    if db.query(AuditLogModel).count() == 0:
        db.add(
            AuditLogModel(
                actor_username="system",
                action="INITIAL_SEED",
                module="Database",
                entity_id="SYSTEM",
                changes_summary=(
                    f"Seeded {len(state.complaints)} de-identified records "
                    f"and {len(state.cases)} Issue Cases."
                ),
            )
        )

    if db.query(DatasetUpload).count() == 0:
        db.add(
            DatasetUpload(
                filename="synthetic_complaints.csv",
                uploaded_by="system",
                total_rows=len(state.complaints),
                processed_rows=len(state.complaints),
                failed_rows=0,
                pii_redactions=0,
                status="Completed",
            )
        )


def seed_roles_only(db: Session) -> None:
    """Ensure schema and base RBAC roles exist without seeding demo accounts or data."""
    Base.metadata.create_all(bind=engine)
    if db.query(Role).count() == 0:
        db.add_all(
            [
                Role(
                    name="Administrator",
                    description="Full platform & user governance access",
                ),
                Role(
                    name="Department Official",
                    description="Review Issue Cases, verify root causes, manage interventions",
                ),
                Role(
                    name="Analyst",
                    description="Read-only analytics, reports, and impact review",
                ),
            ]
        )
    db.commit()


def seed_database(db: Session, state: EngineState) -> None:
    """Create tables and seed initial synthetic & RBAC data if empty."""
    Base.metadata.create_all(bind=engine)
    _seed_roles_and_users(db)
    _seed_taxonomy(db)
    _seed_complaints_and_cases(db, state)
    _seed_integrity_and_alerts(db, state)
    _seed_interventions_and_meta(db, state)
    db.commit()
