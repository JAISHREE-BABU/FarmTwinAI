"""Database engine/session management + small CRUD helpers used across the
app. SQLite only, zero external services, zero cost."""
from __future__ import annotations

import json
from contextlib import contextmanager
from typing import Iterator, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from config import DB_URL
from database.models import Base

engine = create_engine(DB_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def init_db() -> None:
    """Create all tables if they do not already exist. Safe to call every
    app start-up (idempotent)."""
    Base.metadata.create_all(engine)


@contextmanager
def get_session() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def to_json(obj) -> str:
    return json.dumps(obj, default=str, ensure_ascii=False)


def from_json(text: Optional[str]):
    if not text:
        return {}
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return {}
