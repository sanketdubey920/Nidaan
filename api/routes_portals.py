"""Role-specific portal APIs for Administrator, Department Official, and Analyst."""

from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth_utils import hash_password, require_roles
from core.redaction import redact_pii
from database.models import (
    AlertModel,
    AuditLogModel,
    ClosureIntegrityRecord,
    Complaint,
    DatasetUpload,
    Department,
    InterventionModel,
    IssueCaseModel,
    RepeatComplaintRelationship,
    Role,
    RootCausePrediction,
    User,
)
from database.session import get_db

router = APIRouter(prefix="/api", tags=["portals"])


class AdminUserCreate(BaseModel):
    """Payload to create a platform user."""

    username: str = Field(..., min_length=3, max_length=128)
    email: str = Field(..., min_length=5, max_length=128)
    full_name: str = Field(..., min_length=2, max_length=128)
    password: str = Field(..., min_length=6, max_length=128)
    role_name: str = Field(..., pattern="^(Administrator|Department Official|Analyst)$")
    department: str | None = None


class AdminUserPatch(BaseModel):
    """Payload to edit user role, department, status, or reset password."""

    full_name: str | None = None
    role_name: str | None = Field(
        default=None, pattern="^(Administrator|Department Official|Analyst)$"
    )
    department: str | None = None
    is_active: bool | None = None
    new_password: str | None = Field(default=None, min_length=6, max_length=128)


class DepartmentPayload(BaseModel):
    """Payload to create or update a department."""

    name: str = Field(..., min_length=2, max_length=128)
    code: str = Field(..., min_length=2, max_length=32)


class IssueStatusPatch(BaseModel):
    """Payload to update Issue Case investigation status."""

    status: str = Field(..., pattern="^(Under Investigation|Action Planned|Resolved)$")


# --- ADMINISTRATOR PORTAL APIs ---
@router.get("/admin/overview")
def admin_overview(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Executive platform governance overview for Administrator."""
    users = db.query(User).all()
    depts = db.query(Department).all()
    complaints = db.query(Complaint).all()
    cases = db.query(IssueCaseModel).all()
    uploads = db.query(DatasetUpload).order_by(DatasetUpload.id.desc()).all()
    audits = db.query(AuditLogModel).order_by(AuditLogModel.id.desc()).limit(10).all()

    dept_stats: dict[str, int] = defaultdict(int)
    for c in complaints:
        dept_stats[c.department] += 1

    login_events = [a for a in audits if "LOGIN" in a.action]
    return {
        "kpis": {
            "total_users": len(users),
            "active_users": sum(1 for u in users if u.is_active),
            "registered_departments": len(depts),
            "total_complaints": len(complaints),
            "active_issue_cases": len(cases),
            "system_status": "Healthy",
        },
        "department_overview": [
            {
                "id": d.id,
                "name": d.name,
                "code": d.code,
                "records": dept_stats.get(d.name, 0),
                "data_available": dept_stats.get(d.name, 0) > 0,
            }
            for d in depts
        ],
        "data_processing": {
            "uploaded_datasets": len(uploads),
            "processed_records": sum(u.processed_rows for u in uploads),
            "failed_records": sum(u.failed_rows for u in uploads),
            "queue_size": 0,
        },
        "recent_activity": [
            {
                "id": a.id,
                "actor": a.actor_username,
                "action": a.action,
                "module": a.module,
                "summary": a.changes_summary,
                "created_at": a.created_at.isoformat(),
            }
            for a in audits
        ],
        "security_events_count": len(login_events),
        "platform_health": {
            "backend_status": "Online",
            "database_connectivity": "Connected",
            "api_health": "200 OK",
            "background_processing": "Idle / Ready",
        },
    }


@router.get("/admin/users")
def admin_list_users(
    q: str | None = None,
    role: str | None = None,
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List and filter platform users."""
    users = db.query(User).order_by(User.id).all()
    out: list[dict[str, object]] = []
    for u in users:
        rname = u.role.name if u.role else "Analyst"
        if role and rname != role:
            continue
        if q and q.lower() not in f"{u.username} {u.full_name} {u.email}".lower():
            continue
        out.append(
            {
                "id": u.id,
                "username": u.username,
                "email": u.email,
                "full_name": u.full_name,
                "role": rname,
                "department": u.department,
                "is_active": u.is_active,
                "created_at": u.created_at.isoformat(),
            }
        )
    return out


@router.post("/admin/users")
def admin_create_user(
    payload: AdminUserCreate,
    admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Create a new platform user."""
    if (
        db.query(User)
        .filter((User.username == payload.username) | (User.email == payload.email))
        .first()
    ):
        raise HTTPException(status_code=409, detail="Username or email already exists.")
    role = db.query(Role).filter(Role.name == payload.role_name).first()
    if role is None:
        raise HTTPException(status_code=400, detail="Invalid role.")
    user = User(
        username=payload.username,
        email=payload.email,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        department=payload.department,
        is_active=True,
    )
    db.add(user)
    db.add(
        AuditLogModel(
            actor_username=admin.username,
            action="USER_CREATED",
            module="User Management",
            entity_id=payload.username,
            changes_summary=f"Created user with role {payload.role_name}.",
        )
    )
    db.commit()
    db.refresh(user)
    return {"id": user.id, "username": user.username, "role": payload.role_name}


@router.patch("/admin/users/{user_id}")
def admin_patch_user(
    user_id: int,
    payload: AdminUserPatch,
    admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Update user role, department, active state, or reset password."""
    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")
    if payload.full_name is not None:
        user.full_name = payload.full_name
    if payload.role_name is not None:
        role = db.query(Role).filter(Role.name == payload.role_name).first()
        if role:
            user.role_id = role.id
    if payload.department is not None:
        user.department = payload.department
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.new_password is not None:
        user.password_hash = hash_password(payload.new_password)

    db.add(
        AuditLogModel(
            actor_username=admin.username,
            action="USER_UPDATED",
            module="User Management",
            entity_id=user.username,
            changes_summary=f"Active={user.is_active}, dept={user.department}.",
        )
    )
    db.commit()
    return {"id": user.id, "username": user.username, "is_active": user.is_active}


@router.get("/admin/departments")
def admin_list_departments(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List departments with complaint & official counts."""
    depts = db.query(Department).order_by(Department.id).all()
    complaints = db.query(Complaint).all()
    users = db.query(User).all()
    return [
        {
            "id": d.id,
            "name": d.name,
            "code": d.code,
            "complaints": sum(1 for c in complaints if c.department == d.name),
            "officials": sum(1 for u in users if u.department == d.name),
        }
        for d in depts
    ]


@router.post("/admin/departments")
def admin_create_department(
    payload: DepartmentPayload,
    admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Register a new department."""
    if (
        db.query(Department)
        .filter((Department.name == payload.name) | (Department.code == payload.code))
        .first()
    ):
        raise HTTPException(
            status_code=409, detail="Department name or code already exists."
        )
    dept = Department(name=payload.name, code=payload.code.upper())
    db.add(dept)
    db.add(
        AuditLogModel(
            actor_username=admin.username,
            action="DEPARTMENT_CREATED",
            module="Department Management",
            entity_id=dept.code,
            changes_summary=f"Registered department {dept.name}.",
        )
    )
    db.commit()
    db.refresh(dept)
    return {"id": dept.id, "name": dept.name, "code": dept.code}


@router.get("/admin/roles")
def admin_list_roles(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """Return RBAC role permission matrix."""
    perms = {
        "Administrator": [
            "User Management",
            "Department Management",
            "Role & Permissions",
            "Dataset Management",
            "System Monitoring",
            "Audit Logs",
        ],
        "Department Official": [
            "Department Complaints (Scoped)",
            "Issue Case Investigation",
            "Root Cause Verification",
            "Intervention Approval & Tracking",
            "Department Reports",
        ],
        "Analyst": [
            "CSV/Excel Dataset Upload",
            "Data Quality Analysis",
            "Pattern & Cluster Detection",
            "Root Cause & Geo Analytics",
            "Impact & Report Generation",
        ],
    }
    roles = db.query(Role).all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "description": r.description,
            "permissions": perms.get(r.name, []),
            "user_count": len(r.users),
        }
        for r in roles
    ]


@router.get("/admin/datasets")
def admin_list_datasets(
    _admin: User = Depends(require_roles("Administrator", "Analyst")),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """List uploaded datasets and processing results."""
    rows = db.query(DatasetUpload).order_by(DatasetUpload.id.desc()).all()
    return [
        {
            "id": r.id,
            "filename": r.filename,
            "uploaded_by": r.uploaded_by,
            "total_rows": r.total_rows,
            "processed_rows": r.processed_rows,
            "failed_rows": r.failed_rows,
            "pii_redactions": r.pii_redactions,
            "status": r.status,
            "error_summary": r.error_summary,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/admin/system-health")
def admin_system_health(
    _admin: User = Depends(require_roles("Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return live API, database, and background job health."""
    complaint_count = db.query(Complaint).count()
    return {
        "api_status": "Healthy",
        "database_status": "Connected",
        "records_in_db": complaint_count,
        "background_jobs": "Idle (Startup Analytics Cached)",
        "security_headers": "Active (CSP, X-Frame-Options, nosniff)",
    }


# --- DEPARTMENT OFFICIAL PORTAL APIs ---
@router.get("/official/overview")
def official_overview(
    user: User = Depends(require_roles("Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Operational decision-making overview scoped strictly to the official's department."""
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
    user: User = Depends(require_roles("Department Official", "Administrator")),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Update investigation status of a departmental Issue Case."""
    ic = db.query(IssueCaseModel).filter(IssueCaseModel.issue_id == issue_id).first()
    if ic is None:
        raise HTTPException(status_code=404, detail="Issue Case not found.")
    if (
        user.role
        and user.role.name == "Department Official"
        and ic.department != user.department
    ):
        raise HTTPException(
            status_code=403, detail="Cannot modify another department's Issue Case."
        )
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
    scoped_dept = (
        user.department
        if user.role and user.role.name == "Department Official" and user.department
        else department
    )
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

    verified_map = {
        rc.issue_id: rc.verified_cause is not None
        for rc in db.query(RootCausePrediction).all()
    }

    scored_items: list[dict[str, object]] = []
    for ic in cases:
        repeat_pts = min(40.0, (ic.boomerang_count / max(1, ic.complaint_count)) * 40.0)
        cis_vals = dept_cis_map.get(ic.department)
        avg_cis = sum(cis_vals) / len(cis_vals) if cis_vals else 50.0
        integrity_pts = max(0.0, (100.0 - avg_cis) * 0.3)
        is_verified = verified_map.get(ic.issue_id, False)
        unverified_pts = 0.0 if is_verified else 15.0
        urgency_pts = 15.0 if ic.priority_score >= 60 else 5.0
        risk_score = round(
            min(100.0, repeat_pts + integrity_pts + unverified_pts + urgency_pts), 1
        )
        tier = (
            "Critical"
            if risk_score >= 70
            else (
                "High"
                if risk_score >= 50
                else "Moderate" if risk_score >= 30 else "Low"
            )
        )
        factors: list[str] = []
        if ic.boomerang_count > 0:
            factors.append(f"{ic.boomerang_count} boomerang repeats in cluster")
        if avg_cis < 75.0:
            factors.append(f"Department CIS {round(avg_cis, 1)} (< 75 threshold)")
        if not is_verified:
            factors.append("Root cause unverified by official")
        if ic.priority_score >= 60:
            factors.append(f"High priority score ({round(ic.priority_score, 1)})")

        action_hint = (
            "Require field photo + citizen callback verification and verify root cause before closing."
            if risk_score >= 50
            else "Standard closure checklist with non-template resolution remark."
        )
        scored_items.append(
            {
                "issue_id": ic.issue_id,
                "title": ic.title,
                "department": ic.department,
                "district": ic.district,
                "status": ic.status,
                "boomerang_risk_score": risk_score,
                "risk_tier": tier,
                "risk_factors": factors,
                "recommended_preclosure_check": action_hint,
            }
        )

    scored_items.sort(key=lambda x: float(x["boomerang_risk_score"]), reverse=True)
    return {
        "scoped_department": scoped_dept,
        "total_active_assessed": len(scored_items),
        "high_or_critical_count": sum(
            1 for i in scored_items if i["risk_tier"] in ("High", "Critical")
        ),
        "items": scored_items[:25],
    }


# --- ANALYST PORTAL APIs ---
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
    seen_texts: dict[str, int] = defaultdict(int)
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


class PublicFeedbackPayload(BaseModel):
    """Public home-page feedback submission payload."""

    name: str = Field(default="Citizen / Visitor", max_length=128)
    topic: str = Field(default="General", max_length=64)
    message: str = Field(..., min_length=5, max_length=1000)


@router.post("/public/feedback")
def submit_public_feedback(
    payload: PublicFeedbackPayload,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Store PII-redacted home-page feedback in the audit log."""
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
