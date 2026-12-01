"""Issue Cases, Root Cause, Repeat Complaints, Integrity, and Geographic APIs."""

from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth_utils import (
    enforce_department_scope,
    get_optional_user,
    official_department,
    require_roles,
)
from app.security import PostRateLimiter
from database.models import (
    AuditLogModel,
    ClosureIntegrityRecord,
    Complaint,
    District,
    IssueCaseModel,
    IssueCaseRelationship,
    RepeatComplaintRelationship,
    RootCauseFeedback,
    RootCausePrediction,
    User,
)
from database.query_utils import resolve_sort_order, safe_commit_or_conflict
from database.session import get_db

router = APIRouter(tags=["intelligence-analytics"])
_analytics_rate_limiter = PostRateLimiter()
_ISSUE_SORT_COLUMNS = {
    "priority_score": IssueCaseModel.priority_score,
    "created_at": IssueCaseModel.created_at,
    "complaint_count": IssueCaseModel.complaint_count,
    "status": IssueCaseModel.status,
}


class RootCauseFeedbackPayload(BaseModel):
    """Human verification payload for Root Cause Analysis."""

    decision: str = Field(..., pattern="^(Accept|Reject|Modify)$")
    modified_cause: str | None = Field(default=None, max_length=64)
    comments: str = Field(default="", max_length=500)


@router.get("/issue-cases")
def list_issue_cases(
    priority: str | None = Query(default=None, max_length=32),
    status: str | None = Query(default=None, max_length=64),
    sort_by: str | None = Query(default=None, max_length=32),
    sort_dir: str | None = Query(default="desc", max_length=8),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """List Issue Cases with summary counts (scoped for Department Official)."""
    q = db.query(IssueCaseModel)
    dept = official_department(user)
    if dept:
        q = q.filter(IssueCaseModel.department == dept)
    if priority:
        q = q.filter(IssueCaseModel.priority_label == priority)
    if status:
        q = q.filter(IssueCaseModel.status == status)
    order_expr = resolve_sort_order(
        sort_by,
        sort_dir,
        _ISSUE_SORT_COLUMNS,
        default_key="priority_score",
        default_dir="desc",
    )
    items = q.order_by(order_expr).all()
    all_q = db.query(IssueCaseModel)
    if dept:
        all_q = all_q.filter(IssueCaseModel.department == dept)
    all_cases = all_q.all()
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
    issue_id: str = Path(..., min_length=2, max_length=64),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Return full Issue Case detail with timeline, root cause, and evidence."""
    ic = db.query(IssueCaseModel).filter(IssueCaseModel.issue_id == issue_id).first()
    if ic is None:
        raise HTTPException(status_code=404, detail="Issue Case not found.")
    if user:
        enforce_department_scope(user, ic.department)

    cids = [
        r.complaint_id
        for r in db.query(IssueCaseRelationship)
        .filter(IssueCaseRelationship.issue_id == issue_id)
        .all()
    ]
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
    safe_commit_or_conflict(db, "Unable to save root-cause feedback.")
    return {"cases_analysed": len(state.cases), "status": "completed"}


@router.get("/root-cause")
def list_root_causes(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> list[dict[str, object]]:
    """List system root cause predictions and human verification status."""
    cases_q = db.query(IssueCaseModel)
    dept = official_department(user)
    if dept:
        cases_q = cases_q.filter(IssueCaseModel.department == dept)
    cases = {c.issue_id: c for c in cases_q.all()}
    if dept:
        preds = (
            db.query(RootCausePrediction)
            .filter(RootCausePrediction.issue_id.in_(list(cases.keys())))
            .all()
            if cases
            else []
        )
    else:
        preds = db.query(RootCausePrediction).all()

    fb_by_issue: dict[str, list[dict[str, str]]] = defaultdict(list)
    for fb in db.query(RootCauseFeedback).order_by(RootCauseFeedback.id.desc()).all():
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
                    "Insufficient Evidence - Manual Investigation Required."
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
    issue_id: str = Path(..., min_length=2, max_length=64),
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
) -> dict[str, object]:
    """Get single Root Cause prediction."""
    found = next(
        (x for x in list_root_causes(db=db, user=user) if x["issue_id"] == issue_id),
        None,
    )
    if found is None:
        raise HTTPException(status_code=404, detail="Root cause record not found.")
    return found


@router.post("/root-cause/{issue_id}/feedback")
def submit_root_cause_feedback(
    payload: RootCauseFeedbackPayload,
    request: Request,
    issue_id: str = Path(..., min_length=2, max_length=64),
    user: User = Depends(require_roles("Administrator", "Department Official")),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Human verification of AI root cause hypothesis (Accept/Reject/Modify)."""
    _analytics_rate_limiter.check(request)
    pred = (
        db.query(RootCausePrediction)
        .filter(RootCausePrediction.issue_id == issue_id)
        .first()
    )
    if pred is None:
        raise HTTPException(status_code=404, detail="Root cause prediction not found.")
    ic = db.query(IssueCaseModel).filter(IssueCaseModel.issue_id == issue_id).first()
    if ic is not None:
        enforce_department_scope(user, ic.department)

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

    db.add(
        RootCauseFeedback(
            issue_id=issue_id,
            decision=payload.decision,
            modified_cause=payload.modified_cause,
            comments=payload.comments,
            reviewer_username=user.username,
        )
    )
    db.add(
        AuditLogModel(
            actor_username=user.username,
            action=f"ROOT_CAUSE_{payload.decision.upper()}",
            module="Root Cause Analysis",
            entity_id=issue_id,
            changes_summary=(
                f"Decision={payload.decision}; "
                f"cause={pred.verified_cause or pred.predicted_cause}."
            ),
        )
    )
    safe_commit_or_conflict(db, "Unable to save root-cause feedback.")
    return {
        "issue_id": issue_id,
        "verification_status": pred.verification_status,
        "verified_cause": pred.verified_cause,
    }


@router.get("/repeat-complaints")
def list_repeat_complaints(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return boomerang and repeat complaint analytics and relationships."""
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
    complaint_id: str = Path(..., min_length=2, max_length=64),
    db: Session = Depends(get_db),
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
        "governance_note": (
            "Process/office-level signal only — never an individual officer ranking. "
            "Weights are experimental hypotheses."
        ),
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
    unit_name: str = Path(..., min_length=2, max_length=64),
    db: Session = Depends(get_db),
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


@router.get("/geographic/districts")
def get_geographic_districts(
    department: str | None = Query(default=None, max_length=128),
    user: User | None = Depends(get_optional_user),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """Return synthetic MP district coordinates and SQL-aggregated complaint counts."""
    if user and department:
        enforce_department_scope(user, department)
    effective_dept = official_department(user) or department

    districts = db.query(District).all()
    agg_q = db.query(
        Complaint.district,
        func.count(func.distinct(Complaint.id)),
        func.count(func.distinct(RepeatComplaintRelationship.repeat_complaint_id)),
    ).outerjoin(
        RepeatComplaintRelationship,
        Complaint.complaint_id == RepeatComplaintRelationship.repeat_complaint_id,
    )
    if effective_dept:
        agg_q = agg_q.filter(Complaint.department == effective_dept)

    by_dist: dict[str, tuple[int, int]] = {
        str(dist): (int(total), int(repeats))
        for dist, total, repeats in agg_q.group_by(Complaint.district).all()
    }

    return [
        {
            "district": d.name,
            "latitude": d.latitude,
            "longitude": d.longitude,
            "population": d.population,
            "is_synthetic": d.is_synthetic,
            "complaint_count": by_dist.get(d.name, (0, 0))[0],
            "repeat_count": by_dist.get(d.name, (0, 0))[1],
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
