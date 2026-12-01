"""Official, Analyst workspace, and public feedback API routes."""

from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth_utils import enforce_department_scope, official_department, require_roles
from app.security import PostRateLimiter
from core.boomerang import ActiveCaseSnapshot, compute_preclosure_boomerang_risk
from core.redaction import redact_pii
from database.models import (
    AlertModel,
    AuditLogModel,
    ClosureIntegrityRecord,
    Complaint,
    DatasetUpload,
    InterventionModel,
    IssueCaseModel,
    RepeatComplaintRelationship,
    RootCausePrediction,
    User,
)
from database.session import get_db

router = APIRouter(tags=["workspace"])
_workspace_rate_limiter = PostRateLimiter()


class IssueStatusPatch(BaseModel):
    """Payload to update Issue Case investigation status."""

    status: str = Field(..., pattern="^(Under Investigation|Action Planned|Resolved)$")


class PublicFeedbackPayload(BaseModel):
    """Public home-page feedback submission payload."""

    name: str = Field(default="Citizen / Visitor", max_length=128)
    topic: str = Field(default="General", max_length=64)
    message: str = Field(..., min_length=5, max_length=1000)


@router.get("/official/overview")
def official_overview(
    user: User = Depends(require_roles("Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Operational overview scoped strictly to the official's department."""
    dept = user.department or "Public Health Engineering"
    complaints = db.query(Complaint).filter(Complaint.department == dept).all()
    cases = (
        db.query(IssueCaseModel)
        .filter(IssueCaseModel.department == dept)
        .order_by(IssueCaseModel.priority_score.desc())
        .all()
    )
    case_ids = {c.issue_id for c in cases}
    preds = [p for p in db.query(RootCausePrediction).all() if p.issue_id in case_ids]
    pending_rc = sum(1 for p in preds if p.verification_status != "Verified Finding")
    interventions = (
        db.query(InterventionModel).filter(InterventionModel.department == dept).all()
    )
    pending_iv = sum(
        1 for iv in interventions if iv.status in ("Pending Approval", "In Progress")
    )

    dept_cids = {c.complaint_id for c in complaints}
    repeats = [
        r
        for r in db.query(RepeatComplaintRelationship).all()
        if r.repeat_complaint_id in dept_cids
    ]
    alerts = (
        db.query(AlertModel)
        .filter(AlertModel.department == dept, AlertModel.status == "Active")
        .all()
    )

    weekly: dict[str, int] = defaultdict(int)
    for c in complaints:
        weekly[c.created_at.strftime("%Y-W%W")] += 1

    return {
        "department": dept,
        "kpis": {
            "department_complaints": len(complaints),
            "active_issue_cases": len(cases),
            "repeat_complaints": len(repeats),
            "high_priority_issues": sum(
                1 for c in cases if c.priority_label in ("High", "Critical")
            ),
            "pending_root_cause_reviews": pending_rc,
            "pending_interventions": pending_iv,
        },
        "priority_issues": [
            {
                "issue_id": c.issue_id,
                "title": c.title,
                "ward": c.ward,
                "district": c.district,
                "priority_score": c.priority_score,
                "priority_label": c.priority_label,
                "status": c.status,
            }
            for c in cases[:6]
        ],
        "root_cause_recommendations": [
            {
                "issue_id": p.issue_id,
                "predicted_cause": p.predicted_cause,
                "confidence": p.confidence,
                "verification_status": p.verification_status,
                "recommended_action": p.recommended_action,
            }
            for p in preds[:5]
        ],
        "pending_actions": [
            {
                "intervention_id": iv.intervention_id,
                "recommended_action": iv.recommended_action,
                "ward": iv.ward,
                "status": iv.status,
                "progress_pct": iv.progress_pct,
            }
            for iv in interventions
        ],
        "trends": [{"week": k, "count": v} for k, v in sorted(weekly.items())[-12:]],
        "critical_notifications": [
            {
                "id": a.id,
                "title": a.title,
                "location": a.location,
                "severity": a.severity,
            }
            for a in alerts
        ],
    }


@router.patch("/official/issue-cases/{issue_id}/status")
def update_issue_status(
    issue_id: str,
    payload: IssueStatusPatch,
    request: Request,
    user: User = Depends(require_roles("Department Official", "Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Update investigation status of a departmental Issue Case."""
    _workspace_rate_limiter.check(request)
    ic = db.query(IssueCaseModel).filter(IssueCaseModel.issue_id == issue_id).first()
    if ic is None:
        raise HTTPException(status_code=404, detail="Issue Case not found.")
    enforce_department_scope(user, ic.department)
    ic.status = payload.status
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action="ISSUE_STATUS_UPDATED",
            module="Issue Cases",
            entity_id=issue_id,
            changes_summary=f"Status updated to {payload.status}.",
        )
    )
    db.commit()
    return {"issue_id": issue_id, "status": ic.status}


@router.get("/official/boomerang-risk")
def get_preclosure_boomerang_risk(
    department: str | None = None,
    user: User = Depends(
        require_roles("Department Official", "Administrator", "Analyst")
    ),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Score active Issue Cases for pre-closure boomerang (re-open) risk."""
    scoped_dept = official_department(user) or department
    cases_q = db.query(IssueCaseModel).filter(
        IssueCaseModel.status.notin_(["Closed", "Resolved"])
    )
    if scoped_dept:
        cases_q = cases_q.filter(IssueCaseModel.department == scoped_dept)
    cases = cases_q.all()

    dept_cis_map: dict[str, list[float]] = defaultdict(list)
    for rec in (
        db.query(ClosureIntegrityRecord)
        .filter(
            ClosureIntegrityRecord.suppressed.is_(False),
            ClosureIntegrityRecord.cis_score.is_not(None),
        )
        .all()
    ):
        if rec.cis_score is not None:
            dept_cis_map[rec.department].append(float(rec.cis_score))

    verified_ids = {
        rc.issue_id
        for rc in db.query(RootCausePrediction).all()
        if rc.verified_cause is not None
    }
    dept_avg_cis = {
        dept: sum(vals) / len(vals) for dept, vals in dept_cis_map.items() if vals
    }
    snapshots = [
        ActiveCaseSnapshot(
            issue_id=ic.issue_id,
            title=ic.title,
            department=ic.department,
            district=ic.district,
            status=ic.status,
            complaint_count=ic.complaint_count,
            boomerang_count=ic.boomerang_count,
            priority_score=ic.priority_score,
        )
        for ic in cases
    ]
    scored_items = compute_preclosure_boomerang_risk(
        snapshots, dept_avg_cis, verified_ids
    )
    return {
        "scoped_department": scoped_dept,
        "total_active_assessed": len(scored_items),
        "high_or_critical_count": sum(
            1 for i in scored_items if i["risk_tier"] in ("High", "Critical")
        ),
        "items": scored_items[:25],
    }


@router.get("/analyst/overview")
def analyst_overview(
    _user: User = Depends(require_roles("Analyst", "Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Data-intensive analytics workspace overview for Analyst."""
    complaints = db.query(Complaint).all()
    cases = db.query(IssueCaseModel).all()
    preds = db.query(RootCausePrediction).all()
    repeats = db.query(RepeatComplaintRelationship).all()
    alerts = db.query(AlertModel).all()
    uploads = db.query(DatasetUpload).order_by(DatasetUpload.id.desc()).limit(5).all()

    total = len(complaints)
    missing_remarks = sum(
        1
        for c in complaints
        if c.closure_type != "PENDING" and not c.closure_remark.strip()
    )
    unverified_preds = sum(
        1 for p in preds if p.verification_status != "Verified Finding"
    )
    repeat_rate = round((len(repeats) / total) * 100.0, 1) if total else 0.0

    rc_dist: dict[str, int] = defaultdict(int)
    for p in preds:
        rc_dist[p.predicted_cause] += 1

    svc_trends: dict[str, int] = defaultdict(int)
    for c in complaints:
        svc_trends[c.service_category] += 1

    return {
        "kpis": {
            "total_records_analysed": total,
            "detected_patterns": len(cases),
            "generated_issue_cases": len(cases),
            "repeat_complaint_rate": repeat_rate,
            "root_cause_predictions": len(preds),
            "active_anomalies": sum(1 for a in alerts if a.status == "Active"),
        },
        "data_quality": {
            "records_processed": total,
            "completeness_pct": (
                round(((total - missing_remarks) / total) * 100.0, 1)
                if total
                else 100.0
            ),
            "missing_remarks": missing_remarks,
            "invalid_records": 0,
        },
        "root_cause_distribution": [
            {"cause": k, "count": v} for k, v in sorted(rc_dist.items())
        ],
        "unverified_predictions": unverified_preds,
        "service_distribution": [
            {"service": k, "count": v} for k, v in sorted(svc_trends.items())
        ],
        "recent_uploads": [
            {
                "id": u.id,
                "filename": u.filename,
                "processed_rows": u.processed_rows,
                "pii_redactions": u.pii_redactions,
                "status": u.status,
                "created_at": u.created_at.isoformat(),
            }
            for u in uploads
        ],
    }


@router.get("/analyst/data-quality")
def analyst_data_quality(
    _user: User = Depends(require_roles("Analyst", "Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Detailed data quality metrics for Analyst Data Quality page."""
    complaints = db.query(Complaint).all()
    total = len(complaints)
    missing_closed_at = sum(
        1 for c in complaints if c.status == "CLOSED" and c.closed_at is None
    )
    missing_remarks = sum(
        1 for c in complaints if c.status == "CLOSED" and not c.closure_remark.strip()
    )
    seen_texts: dict[tuple[str, str, str], int] = defaultdict(int)
    for c in complaints:
        seen_texts[(c.ward, c.complainant_hash, c.text[:60])] += 1
    exact_dups = sum(cnt - 1 for cnt in seen_texts.values() if cnt > 1)

    return {
        "total_records": total,
        "completeness_score": (
            round(((total - missing_remarks) / total) * 100.0, 1) if total else 100.0
        ),
        "missing_closed_at": missing_closed_at,
        "missing_closure_remarks": missing_remarks,
        "exact_duplicate_filings": exact_dups,
        "invalid_records": 0,
    }


@router.post("/public/feedback")
def submit_public_feedback(
    payload: PublicFeedbackPayload,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Store PII-redacted home-page feedback in the audit log."""
    _workspace_rate_limiter.check(request)
    clean_msg = redact_pii(payload.message).redacted_text
    clean_name = redact_pii(payload.name).redacted_text or "Visitor"
    db.add(
        AuditLogModel(
            actor_username=clean_name[:120],
            action="PUBLIC_FEEDBACK_SUBMITTED",
            module="Public Feedback",
            entity_id=payload.topic[:64],
            changes_summary=clean_msg[:400],
        )
    )
    db.commit()
    return {
        "status": "received",
        "message": "Thank you. Your feedback has been recorded.",
    }
