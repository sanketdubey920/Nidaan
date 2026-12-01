"""Shared parameterized query helpers, sort allowlists, and safe DB commit guards."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement


def escape_like(term: str) -> str:
    """Escape SQL LIKE/ILIKE metacharacters (`\\`, `%`, `_`) for literal matching."""
    cleaned = term.strip()
    escaped = cleaned.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


def resolve_sort_order(
    sort_by: str | None,
    sort_dir: str | None,
    allowed: Mapping[str, ColumnElement[Any]],
    default_key: str,
    default_dir: str = "desc",
) -> Any:
    """Resolve an ORDER BY expression strictly from an explicit column allowlist."""
    key = (sort_by or default_key).strip().lower()
    col = allowed.get(key)
    if col is None:
        raise HTTPException(
            status_code=422,
            detail=f"Unsupported sort_by field. Allowed: {', '.join(allowed.keys())}.",
        )
    direction = (sort_dir or default_dir).strip().lower()
    if direction == "asc":
        return col.asc()
    if direction == "desc":
        return col.desc()
    raise HTTPException(
        status_code=422,
        detail="Unsupported sort_dir. Allowed: asc, desc.",
    )


def safe_commit_or_conflict(
    db: Session, conflict_detail: str = "Resource conflict or constraint violation."
) -> None:
    """Commit transaction cleanly, translating IntegrityError without leaking SQL internals."""
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail=conflict_detail) from exc
