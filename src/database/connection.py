"""SQLite database connection and session management for SentinelOps."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

DEFAULT_DB_PATH = Path("data/sentinelops.db")


class Base(DeclarativeBase):
    """Base class for SQLAlchemy ORM models."""


def create_db_engine(db_path: str | Path = DEFAULT_DB_PATH):
    """Create a SQLite SQLAlchemy engine, ensuring parent directory exists."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    return create_engine(
        f"sqlite:///{path.as_posix()}",
        connect_args={"check_same_thread": False},
    )


engine = create_db_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db(target_engine=None) -> None:
    """Create all database tables if they do not exist."""
    from src.database import models  # noqa: F401

    Base.metadata.create_all(bind=target_engine or engine)


def check_db_connection(db: Session) -> bool:
    """Verify database connectivity with a lightweight query."""
    try:
        db.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def get_db() -> Generator[Session, None, None]:
    """FastAPI dependency yielding a database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
