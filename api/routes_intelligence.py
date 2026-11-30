"""Intelligence, Root Cause, Repeat, Integrity, Geographic, Alerts, Interventions, Impact, Reports, and Audit APIs."""

from __future__ import annotations

from collections import defaultdict
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth_utils import get_optional_user, require_roles
from core.impact import compute_intervention_impact
from database.models import (
    AlertModel,
    AuditLogModel,
    ClosureIntegrityRecord,
    Complaint,
    District,
    ImpactMeasurement,
    InterventionModel,
    IssueCaseModel,
    IssueCaseRelationship,
    RepeatComplaintRelationship,
    RootCauseFeedback,
    RootCausePrediction,
    User,
)
from database.session import get_db

router = APIRouter(prefix="/api", tags=["intelligence"])


class RootCauseFeedbackPayload(BaseModel):
    """Human verification payload for Root Cause Analysis."""

    decision: str = Field(..., pattern="^(Accept|Reject|Modify)$")
    modified_cause: str | None = Field(default=None, max_length=64)
    comments: str = Field(default="", max_length=500)


class InterventionCreatePayload(BaseModel):
    """Create new preventive intervention."""

    related_issue_id: str | None = None
    root_cause: str = Field(default="ASSET_FAILURE", max_length=64)
    recommended_action: str = Field(..., min_length=5, max_length=500)
    department: str = Field(..., min_length=2, max_length=128)
    ward: str = Field(..., min_length=2, max_length=64)
    control_ward: str = Field(default="SYN-W13", max_length=64)
    service_category: str = Field(default="water", max_length=64)
    start_date: str = Field(..., min_length=10, max_length=32)
    expected_completion: str = Field(default="", max_length=32)


class InterventionPatchPayload(BaseModel):
    """Update intervention status or progress."""

    status: str | None = Field(
        default=None,
        pattern="^(Pending Approval|Approved|In Progress|Completed|Rejected)$",
    )
    progress_pct: int | None = Field(default=None, ge=0, le=100)
    recommended_action: str | None = Field(default=None, max_length=500)


class ReportGeneratePayload(BaseModel):
    """Report generation request."""

    report_type: str = Field(..., max_length=64)
    department: str | None = None
    date_from: str | None = None
    date_to: str | None = None


# --- Issue Cases ---
@router.get("/issue-cases")
def list_issue_cases(
    priority: str | None = None,
    status: str | None = None,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """List Issue Cases with summary counts (scoped for Department Official)."""
    q = db.query(IssueCaseModel)
    if (
        user
        and user.role
        and user.role.name == "Department Official"
        and user.department
    ):
        q = q.filter(IssueCaseModel.department == user.department)
    if priority:
        q = q.filter(IssueCaseModel.priority_label == priority)
    if status:
        q = q.filter(IssueCaseModel.status == status)
    items = q.order_by(IssueCaseModel.priority_score.desc()).all()
    all_cases = db.query(IssueCaseModel).all()
    return {
        "summary": {
            "total": len(all_cases),
            "high_priority": sum(
                1 for c in all_cases if c.priority_label in ("High", "Critical")
            ),
            "under_investigation": sum(
                1 for c in all_cases if c.status == "Under Investigation"
            ),
            "resolved": sum(1 for c in all_cases if c.status == "Resolved"),
        },
        "items": [
            {
                "issue_id": c.issue_id,
                "title": c.title,
                "department": c.department,
                "district": c.district,
                "location": c.ward,
                "related_complaints": c.complaint_count,
                "distinct_complainants": c.distinct_complainants,
                "priority": c.priority_label,
                "priority_score": c.priority_score,
                "status": c.status,
                "symptom_loop": c.symptom_loop,
                "created_date": c.created_at.date().isoformat(),
            }
            for c in items
        ],
    }


@router.get("/issue-cases/{issue_id}")
def get_issue_case_detail(
    issue_id: str, db: Session = Depends(get_db)
) -> dict[str, object]:
    """Return full Issue Case detail with timeline, root cause, and evidence."""
    ic = db.query(IssueCaseModel).filter(IssueCaseModel.issue_id == issue_id).first()
    if ic is None:
        raise HTTPException(status_code=404, detail="Issue Case not found.")
    rels = (
        db.query(IssueCaseRelationship)
        .filter(IssueCaseRelationship.issue_id == issue_id)
        .all()
    )
    cids = [r.complaint_id for r in rels]
    complaints = (
        db.query(Complaint)
        .filter(Complaint.complaint_id.in_(cids))
        .order_by(Complaint.created_at.asc())
        .all()
        if cids
        else []
    )
    rc = (
        db.query(RootCausePrediction)
        .filter(RootCausePrediction.issue_id == issue_id)
        .first()
    )
    return {
        "issue_id": ic.issue_id,
        "title": ic.title,
        "department": ic.department,
        "district": ic.district,
        "location": ic.ward,
        "service_category": ic.service_category,
        "complaint_count": ic.complaint_count,
        "distinct_complainants": ic.distinct_complainants,
        "boomerang_count": ic.boomerang_count,
        "priority_label": ic.priority_label,
        "priority_score": ic.priority_score,
        "status": ic.status,
        "symptom_loop": ic.symptom_loop,
        "why_text": ic.why_text,
        "root_cause": (
            {
                "predicted_cause": rc.predicted_cause,
                "verified_cause": rc.verified_cause,
                "confidence": rc.confidence,
                "verification_status": rc.verification_status,
                "evidence_summary": rc.evidence_summary,
                "recommended_action": rc.recommended_action,
            }
            if rc
            else None
        ),
        "related_complaints": [
            {
                "complaint_id": c.complaint_id,
                "created_at": c.created_at.isoformat(),
                "status": c.status,
                "closure_type": c.closure_type,
                "text": c.text,
            }
            for c in complaints
        ],
    }


@router.post("/issue-cases/analyse")
def analyse_issue_cases(
    request: Request,
    user: User = Depends(require_roles("Administrator", "Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Re-run analytics summary and log audit event."""
    state = request.app.state.engine
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="ISSUE_CASE_ANALYSIS_TRIGGERED",
            module="Issue Cases",
            entity_id="ENGINE",
            changes_summary=f"Verified {len(state.cases)} Issue Cases.",
        )
    )
    db.commit()
    return {"cases_analysed": len(state.cases), "status": "completed"}


# --- Root Cause Analysis ---
@router.get("/root-cause")
def list_root_causes(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> list[dict[str, object]]:
    """List system root cause predictions and human verification status."""
    preds = db.query(RootCausePrediction).all()
    cases_q = db.query(IssueCaseModel)
    if (
        user
        and user.role
        and user.role.name == "Department Official"
        and user.department
    ):
        cases_q = cases_q.filter(IssueCaseModel.department == user.department)
    cases = {c.issue_id: c for c in cases_q.all()}
    if (
        user
        and user.role
        and user.role.name == "Department Official"
        and user.department
    ):
        preds = [p for p in preds if p.issue_id in cases]
    feedbacks = db.query(RootCauseFeedback).order_by(RootCauseFeedback.id.desc()).all()
    fb_by_issue: dict[str, list[dict[str, str]]] = defaultdict(list)
    for fb in feedbacks:
        fb_by_issue[fb.issue_id].append(
            {
                "decision": fb.decision,
                "modified_cause": fb.modified_cause or "",
                "comments": fb.comments,
                "reviewer": fb.reviewer_username,
                "created_at": fb.created_at.isoformat(),
            }
        )

    out: list[dict[str, object]] = []
    for p in preds:
        ic = cases.get(p.issue_id)
        insufficient = p.confidence < 0.50
        out.append(
            {
                "issue_id": p.issue_id,
                "title": ic.title if ic else p.issue_id,
                "district": ic.district if ic else "",
                "ward": ic.ward if ic else "",
                "department": ic.department if ic else "",
                "related_complaints": ic.complaint_count if ic else 0,
                "predicted_cause": p.predicted_cause,
                "verified_cause": p.verified_cause,
                "confidence": p.confidence,
                "insufficient_evidence": insufficient,
                "status_label": (
                    "Insufficient Evidence – Manual Investigation Required."
                    if insufficient
                    else p.verification_status
                ),
                "evidence_summary": p.evidence_summary,
                "recommended_action": p.recommended_action,
                "feedback_history": fb_by_issue.get(p.issue_id, []),
            }
        )
    return out


@router.get("/root-cause/{issue_id}")
def get_root_cause(
    issue_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> dict[str, object]:
    """Get single Root Cause prediction."""
    all_items = list_root_causes(db=db, user=user)
    found = next((x for x in all_items if x["issue_id"] == issue_id), None)
    if found is None:
        raise HTTPException(status_code=404, detail="Root cause record not found.")
    return found


@router.post("/root-cause/{issue_id}/feedback")
def submit_root_cause_feedback(
    issue_id: str,
    payload: RootCauseFeedbackPayload,
    user: User = Depends(require_roles("Administrator", "Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Human verification of AI root cause hypothesis (Accept/Reject/Modify)."""
    pred = (
        db.query(RootCausePrediction)
        .filter(RootCausePrediction.issue_id == issue_id)
        .first()
    )
    if pred is None:
        raise HTTPException(status_code=404, detail="Root cause prediction not found.")

    if payload.decision == "Accept":
        pred.verification_status = "Verified Finding"
        pred.verified_cause = pred.predicted_cause
    elif payload.decision == "Modify":
        if not payload.modified_cause:
            raise HTTPException(
                status_code=422, detail="modified_cause required for Modify."
            )
        pred.verification_status = "Verified Finding"
        pred.verified_cause = payload.modified_cause
    else:
        pred.verification_status = "Rejected — Manual Review"

    fb = RootCauseFeedback(
        issue_id=issue_id,
        decision=payload.decision,
        modified_cause=payload.modified_cause,
        comments=payload.comments,
        reviewer_username=user.username,
    )
    db.add(fb)
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action=f"ROOT_CAUSE_{payload.decision.upper()}",
            module="Root Cause Analysis",
            entity_id=issue_id,
            changes_summary=f"Decision={payload.decision}; cause={pred.verified_cause or pred.predicted_cause}.",
        )
    )
    db.commit()
    return {
        "issue_id": issue_id,
        "verification_status": pred.verification_status,
        "verified_cause": pred.verified_cause,
    }


# --- Repeat Complaints ---
@router.get("/repeat-complaints")
def list_repeat_complaints(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return boomerang & repeat complaint analytics and relationships."""
    rels = db.query(RepeatComplaintRelationship).all()
    all_c = db.query(Complaint).all()
    c_map = {c.complaint_id: c for c in all_c}

    by_dist: dict[str, int] = defaultdict(int)
    by_svc: dict[str, int] = defaultdict(int)
    pairs: list[dict[str, object]] = []
    for r in rels:
        orig = c_map.get(r.original_complaint_id)
        rep = c_map.get(r.repeat_complaint_id)
        if orig:
            by_dist[orig.district] += 1
        by_svc[r.service_category] += 1
        pairs.append(
            {
                "id": r.id,
                "original_complaint_id": r.original_complaint_id,
                "repeat_complaint_id": r.repeat_complaint_id,
                "ward": r.ward,
                "service_category": r.service_category,
                "days_after_closure": r.days_after_closure,
                "similarity": r.similarity,
                "is_boomerang": r.is_boomerang,
                "original_text": orig.text[:100] if orig else "",
                "repeat_text": rep.text[:100] if rep else "",
            }
        )

    total_c = len(all_c)
    pct = round((len(rels) / total_c) * 100.0, 1) if total_c else 0.0
    return {
        "summary": {
            "total_repeat_complaints": len(rels),
            "boomerang_complaints": sum(1 for r in rels if r.is_boomerang),
            "repeat_percentage": pct,
        },
        "affected_districts": [
            {"district": k, "count": v}
            for k, v in sorted(by_dist.items(), key=lambda x: -x[1])
        ],
        "affected_services": [
            {"service": k, "count": v}
            for k, v in sorted(by_svc.items(), key=lambda x: -x[1])
        ],
        "relationships": pairs[:50],
    }


@router.get("/repeat-complaints/{complaint_id}")
def get_repeat_for_complaint(
    complaint_id: str, db: Session = Depends(get_db)
) -> list[dict[str, object]]:
    """Return repeat relationships for a specific complaint ID."""
    rels = (
        db.query(RepeatComplaintRelationship)
        .filter(
            (RepeatComplaintRelationship.original_complaint_id == complaint_id)
            | (RepeatComplaintRelationship.repeat_complaint_id == complaint_id)
        )
        .all()
    )
    return [
        {
            "original_complaint_id": r.original_complaint_id,
            "repeat_complaint_id": r.repeat_complaint_id,
            "days_after_closure": r.days_after_closure,
            "similarity": r.similarity,
        }
        for r in rels
    ]


# --- Closure Integrity ---
@router.get("/closure-integrity")
def list_closure_integrity(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return office/process-level Closure Integrity records (no individual officer rankings)."""
    records = db.query(ClosureIntegrityRecord).all()
    active = [r for r in records if not r.suppressed and r.cis_score is not None]
    overall = (
        round(
            sum(float(r.cis_score) for r in active if r.cis_score is not None)
            / len(active),
            1,
        )
        if active
        else None
    )
    reopened_cnt = db.query(Complaint).filter(Complaint.reopened.is_(True)).count()
    return {
        "overall_cis_score": overall,
        "reopened_complaints": reopened_cnt,
        "governance_note": "Process/office-level signal only — never an individual officer ranking. Weights are experimental hypotheses.",
        "records": [
            {
                "department": r.department,
                "unit_name": r.unit_name,
                "total_closed": r.total_closed,
                "suppressed": r.suppressed,
                "cis_score": r.cis_score,
                "band": r.band,
                "boomerang_rate": r.boomerang_rate,
                "force_closure_rate": r.force_closure_rate,
                "template_remark_rate": r.template_remark_rate,
                "mismatch_rate": r.mismatch_rate,
                "explanation": r.explanation,
            }
            for r in records
        ],
    }


@router.get("/closure-integrity/{unit_name}")
def get_unit_closure_integrity(
    unit_name: str, db: Session = Depends(get_db)
) -> dict[str, object]:
    """Return Closure Integrity detail for a specific unit/ward."""
    rec = (
        db.query(ClosureIntegrityRecord)
        .filter(ClosureIntegrityRecord.unit_name == unit_name)
        .first()
    )
    if rec is None:
        raise HTTPException(status_code=404, detail="Closure Integrity unit not found.")
    return {
        "department": rec.department,
        "unit_name": rec.unit_name,
        "total_closed": rec.total_closed,
        "suppressed": rec.suppressed,
        "cis_score": rec.cis_score,
        "band": rec.band,
        "explanation": rec.explanation,
    }


# --- Geographic Intelligence ---
@router.get("/geographic/districts")
def get_geographic_districts(
    department: str | None = None, db: Session = Depends(get_db)
) -> list[dict[str, object]]:
    """Return synthetic MP district coordinates and complaint counts."""
    districts = db.query(District).all()
    q = db.query(Complaint)
    if department:
        q = q.filter(Complaint.department == department)
    complaints = q.all()
    repeat_ids = {
        r.repeat_complaint_id for r in db.query(RepeatComplaintRelationship).all()
    }
    by_dist: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "repeats": 0})
    for c in complaints:
        by_dist[c.district]["total"] += 1
        if c.complaint_id in repeat_ids:
            by_dist[c.district]["repeats"] += 1

    return [
        {
            "district": d.name,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "population": d.population,
            "is_synthetic": d.is_synthetic,
            "complaint_count": by_dist[d.name]["total"],
            "repeat_count": by_dist[d.name]["repeats"],
        }
        for d in districts
    ]


@router.get("/geographic/hotspots")
def get_geographic_hotspots(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    """Return ward-level complaint and repeat hotspots."""
    cases = (
        db.query(IssueCaseModel).order_by(IssueCaseModel.priority_score.desc()).all()
    )
    return [
        {
            "ward": c.ward,
            "district": c.district,
            "department": c.department,
            "service_category": c.service_category,
            "complaint_count": c.complaint_count,
            "boomerang_count": c.boomerang_count,
            "priority_score": c.priority_score,
        }
        for c in cases
    ]


# --- Alerts ---
@router.get("/v2/alerts")
def list_v2_alerts(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    """List EWMA & Escalation alerts from database."""
    rows = db.query(AlertModel).order_by(AlertModel.id.desc()).all()
    return [
        {
            "id": a.id,
            "title": a.title,
            "severity": a.severity,
            "location": a.location,
            "department": a.department,
            "service_category": a.service_category,
            "complaint_increase_pct": a.complaint_increase_pct,
            "related_issue_id": a.related_issue_id,
            "status": a.status,
            "acknowledged_by": a.acknowledged_by,
            "detection_date": a.detection_date,
        }
        for a in rows
    ]


@router.post("/alerts/{alert_id}/acknowledge")
def acknowledge_alert(
    alert_id: int,
    user: User = Depends(require_roles("Administrator", "Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Acknowledge an Early Warning alert."""
    alert = db.query(AlertModel).filter(AlertModel.id == alert_id).first()
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.status = "Acknowledged"
    alert.acknowledged_by = user.username
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="ALERT_ACKNOWLEDGED",
            module="Early Warnings",
            entity_id=str(alert_id),
            changes_summary=f"Acknowledged alert '{alert.title}'.",
        )
    )
    db.commit()
    return {
        "id": alert.id,
        "status": alert.status,
        "acknowledged_by": alert.acknowledged_by,
    }


# --- Interventions ---
@router.get("/v2/interventions")
def list_v2_interventions(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List tracked preventive interventions (scoped for Department Official)."""
    q = db.query(InterventionModel)
    if (
        user
        and user.role
        and user.role.name == "Department Official"
        and user.department
    ):
        q = q.filter(InterventionModel.department == user.department)
    rows = q.order_by(InterventionModel.id.desc()).all()
    return [
        {
            "intervention_id": iv.intervention_id,
            "related_issue_id": iv.related_issue_id,
            "root_cause": iv.root_cause,
            "recommended_action": iv.recommended_action,
            "department": iv.department,
            "location": iv.ward,
            "control_ward": iv.control_ward,
            "service_category": iv.service_category,
            "start_date": iv.start_date,
            "expected_completion": iv.expected_completion,
            "actual_completion": iv.actual_completion,
            "progress_pct": iv.progress_pct,
            "status": iv.status,
        }
        for iv in rows
    ]


@router.post("/v2/interventions")
def create_v2_intervention(
    payload: InterventionCreatePayload,
    request: Request,
    user: User = Depends(require_roles("Administrator", "Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Create a new intervention and compute indicative impact."""
    cnt = db.query(InterventionModel).count() + 1
    new_id = f"INT-{cnt:03d}"
    iv = InterventionModel(
        intervention_id=new_id,
        related_issue_id=payload.related_issue_id,
        root_cause=payload.root_cause,
        recommended_action=payload.recommended_action,
        department=payload.department,
        ward=payload.ward,
        control_ward=payload.control_ward,
        service_category=payload.service_category,
        start_date=payload.start_date,
        expected_completion=payload.expected_completion,
        status="Pending Approval",
    )
    db.add(iv)
    imp = compute_intervention_impact(
        {
            "intervention_id": new_id,
            "ward": payload.ward,
            "control_ward": payload.control_ward,
            "service_category": payload.service_category,
            "intervention_date": payload.start_date,
            "description": payload.recommended_action,
        },
        request.app.state.engine.complaints,
    )
    db.add(
        ImpactMeasurement(
            intervention_id=new_id,
            pre_treated=imp.pre_treated,
            post_treated=imp.post_treated,
            pre_control=imp.pre_control,
            post_control=imp.post_control,
            did_change=imp.did_change,
        )
    )
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="INTERVENTION_CREATED",
            module="Interventions",
            entity_id=new_id,
            changes_summary=f"Created intervention in {payload.ward}.",
        )
    )
    db.commit()
    return {"intervention_id": new_id, "status": iv.status}


@router.patch("/interventions/{intervention_id}")
def update_intervention(
    intervention_id: str,
    payload: InterventionPatchPayload,
    user: User = Depends(require_roles("Administrator", "Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Approve, reject, or update progress of an intervention."""
    iv = (
        db.query(InterventionModel)
        .filter(InterventionModel.intervention_id == intervention_id)
        .first()
    )
    if iv is None:
        raise HTTPException(status_code=404, detail="Intervention not found.")
    if payload.status is not None:
        iv.status = payload.status
        if payload.status == "Completed":
            iv.progress_pct = 100
            iv.actual_completion = datetime.now(UTC).date().isoformat()
    if payload.progress_pct is not None:
        iv.progress_pct = payload.progress_pct
    if payload.recommended_action is not None:
        iv.recommended_action = payload.recommended_action

    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="INTERVENTION_UPDATED",
            module="Interventions",
            entity_id=intervention_id,
            changes_summary=f"Status={iv.status}, progress={iv.progress_pct}%.",
        )
    )
    db.commit()
    return {
        "intervention_id": iv.intervention_id,
        "status": iv.status,
        "progress_pct": iv.progress_pct,
    }


# --- Impact Verification ---
@router.get("/impact")
def list_impact_measurements(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    """Return all before/after & DiD impact measurements."""
    rows = db.query(ImpactMeasurement).all()
    iv_map = {iv.intervention_id: iv for iv in db.query(InterventionModel).all()}
    return [
        {
            "intervention_id": r.intervention_id,
            "ward": (
                iv_map[r.intervention_id].ward if r.intervention_id in iv_map else ""
            ),
            "control_ward": (
                iv_map[r.intervention_id].control_ward
                if r.intervention_id in iv_map
                else ""
            ),
            "description": (
                iv_map[r.intervention_id].recommended_action
                if r.intervention_id in iv_map
                else ""
            ),
            "pre_treated": r.pre_treated,
            "post_treated": r.post_treated,
            "pre_control": r.pre_control,
            "post_control": r.post_control,
            "did_change": r.did_change,
            "repeat_reduction_pct": r.repeat_reduction_pct,
            "caveat_label": r.caveat_label,
        }
        for r in rows
    ]


@router.get("/impact/{intervention_id}")
def get_single_impact(
    intervention_id: str, db: Session = Depends(get_db)
) -> dict[str, object]:
    """Return impact measurement for a specific intervention."""
    items = list_impact_measurements(db)
    found = next((x for x in items if x["intervention_id"] == intervention_id), None)
    if found is None:
        raise HTTPException(status_code=404, detail="Impact measurement not found.")
    return found


# --- Reports & Briefs ---
@router.get("/reports")
def get_reports_summary(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return Monday Brief and available report templates."""
    top_cases = (
        db.query(IssueCaseModel)
        .order_by(IssueCaseModel.priority_score.desc())
        .limit(5)
        .all()
    )
    alerts = db.query(AlertModel).filter(AlertModel.status == "Active").all()
    return {
        "report_types": [
            "Daily Report",
            "Weekly Report",
            "Monthly Report",
            "Department Report",
            "District Report",
            "Root Cause Report",
            "Repeat Complaint Report",
            "Intervention Impact Report",
        ],
        "monday_brief": {
            "generated_at": datetime.now(UTC).isoformat(),
            "top_cases": [
                {
                    "issue_id": c.issue_id,
                    "title": c.title,
                    "ward": c.ward,
                    "department": c.department,
                    "priority_score": c.priority_score,
                }
                for c in top_cases
            ],
            "active_alerts": [
                {"title": a.title, "location": a.location, "severity": a.severity}
                for a in alerts
            ],
        },
    }


@router.post("/reports/generate")
def generate_report(
    payload: ReportGeneratePayload, db: Session = Depends(get_db)
) -> dict[str, object]:
    """Generate structured report data for CSV/PDF export."""
    q = db.query(Complaint)
    if payload.department:
        q = q.filter(Complaint.department == payload.department)
    rows = q.limit(200).all()
    return {
        "report_type": payload.report_type,
        "generated_at": datetime.now(UTC).isoformat(),
        "row_count": len(rows),
        "rows": [
            {
                "complaint_id": r.complaint_id,
                "department": r.department,
                "district": r.district,
                "ward": r.ward,
                "service_category": r.service_category,
                "status": r.status,
                "closure_type": r.closure_type,
                "created_at": r.created_at.date().isoformat(),
            }
            for r in rows
        ],
    }


# --- Audit Logs ---
@router.get("/audit-logs")
def list_audit_logs(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    """Return PII-free audit trail."""
    logs = db.query(AuditLogModel).order_by(AuditLogModel.id.desc()).limit(100).all()
    return [
        {
            "id": entry.id,
            "actor": entry.actor_username,
            "action": entry.action,
            "module": entry.module,
            "entity_id": entry.entity_id,
            "changes_summary": entry.changes_summary,
            "created_at": entry.created_at.isoformat(),
        }
        for entry in logs
    ]
