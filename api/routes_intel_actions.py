"""Alerts, Preventive Interventions, Impact Verification, Reports, and Audit APIs."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth_utils import (
    enforce_department_scope,
    get_optional_user,
    official_department,
    require_roles,
)
from app.security import PostRateLimiter
from core.impact import compute_intervention_impact
from database.models import (
    AlertModel,
    AuditLogModel,
    Complaint,
    ImpactMeasurement,
    InterventionModel,
    IssueCaseModel,
    User,
)
from database.session import get_db
from services.upload_service import sanitize_csv_cell

router = APIRouter(tags=["intelligence-actions"])
_actions_rate_limiter = PostRateLimiter()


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


@router.get("/v2/alerts")
def list_v2_alerts(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List EWMA & Escalation alerts from database (scoped for Department Official)."""
    q = db.query(AlertModel)
    dept = official_department(user)
    if dept:
        q = q.filter(AlertModel.department == dept)
    rows = q.order_by(AlertModel.id.desc()).all()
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
    request: Request,
    user: User = Depends(require_roles("Administrator", "Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Acknowledge an Early Warning alert."""
    _actions_rate_limiter.check(request)
    alert = db.query(AlertModel).filter(AlertModel.id == alert_id).first()
    if alert is None:
        raise HTTPException(status_code=404, detail="Alert not found.")
    enforce_department_scope(user, alert.department)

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


@router.get("/v2/interventions")
def list_v2_interventions(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List tracked preventive interventions (scoped for Department Official)."""
    q = db.query(InterventionModel)
    dept = official_department(user)
    if dept:
        q = q.filter(InterventionModel.department == dept)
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
    _actions_rate_limiter.check(request)
    enforce_department_scope(user, payload.department)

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
    enforce_department_scope(user, iv.department)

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


@router.get("/impact")
def list_impact_measurements(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    """Return all before/after and DiD impact measurements."""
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
    found = next(
        (
            x
            for x in list_impact_measurements(db)
            if x["intervention_id"] == intervention_id
        ),
        None,
    )
    if found is None:
        raise HTTPException(status_code=404, detail="Impact measurement not found.")
    return found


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
    payload: ReportGeneratePayload,
    request: Request,
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Generate structured report data for CSV/PDF export."""
    _actions_rate_limiter.check(request)
    if user and payload.department:
        enforce_department_scope(user, payload.department)
    q = db.query(Complaint)
    dept = official_department(user) or payload.department
    if dept:
        q = q.filter(Complaint.department == dept)
    rows = q.limit(200).all()
    return {
        "report_type": payload.report_type,
        "generated_at": datetime.now(UTC).isoformat(),
        "row_count": len(rows),
        "rows": [
            {
                "complaint_id": sanitize_csv_cell(r.complaint_id),
                "department": sanitize_csv_cell(r.department),
                "district": sanitize_csv_cell(r.district),
                "ward": sanitize_csv_cell(r.ward),
                "service_category": sanitize_csv_cell(r.service_category),
                "status": sanitize_csv_cell(r.status),
                "closure_type": sanitize_csv_cell(r.closure_type),
                "created_at": r.created_at.date().isoformat(),
            }
            for r in rows
        ],
    }


@router.get("/audit-logs")
def list_audit_logs(
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """Return PII-free audit trail (actor identities masked unless Administrator)."""
    is_admin = bool(user and user.role and user.role.name == "Administrator")
    logs = db.query(AuditLogModel).order_by(AuditLogModel.id.desc()).limit(100).all()
    return [
        {
            "id": entry.id,
            "actor": entry.actor_username if is_admin else "Authorized Staff",
            "action": entry.action,
            "module": entry.module,
            "entity_id": entry.entity_id,
            "changes_summary": entry.changes_summary,
            "created_at": entry.created_at.isoformat(),
        }
        for entry in logs
    ]
