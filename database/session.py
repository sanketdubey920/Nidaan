"""SQLAlchemy engine, session factory, and Base class.

Defaults to local SQLite (data/nidaan.db) when DATABASE_URL is not set,
and supports PostgreSQL via DATABASE_URL in production/Docker.
"""

from __future__ import annotations

import os
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import DATA_DIR

DEFAULT_DB_URL = f"sqlite:///{(DATA_DIR / 'nidaan.db').as_posix()}"
DATABASE_URL: str = os.getenv("DATABASE_URL", DEFAULT_DB_URL)

_connect_args = (
    {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
)

engine = create_engine(
    DATABASE_URL,
    connect_args=_connect_args,
    pool_pre_ping=True,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Declarative base for all 15 NIDAAN SQLAlchemy models."""


def get_db() -> Generator[Session]:
    """Yield a database session per request with automatic rollback on failure."""
    db = SessionLocal()
    try:
        yield db
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
