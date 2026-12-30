"""Database engine — auto-switches between SQLite (dev) and PostgreSQL (production).

Set DATABASE_URL environment variable to a PostgreSQL connection string in production.
Example: postgresql://user:password@host:5432/dbname

Locally it falls back to moodsense.db (SQLite).
"""

import os
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

ROOT = Path(__file__).resolve().parents[1]

_raw_url = os.getenv("DATABASE_URL") or os.getenv("MOODSENSE_DB_URL")

if not _raw_url:
    # Local development fallback
    _raw_url = f"sqlite:///{ROOT / 'moodsense.db'}"

# Railway / Heroku provide postgres:// but SQLAlchemy 2.x requires postgresql://
if _raw_url.startswith("postgres://"):
    _raw_url = _raw_url.replace("postgres://", "postgresql://", 1)

DB_URL = _raw_url

# SQLite needs check_same_thread=False; PostgreSQL does not accept it
_connect_args = {"check_same_thread": False} if DB_URL.startswith("sqlite") else {}

engine = create_engine(DB_URL, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()


def init_db() -> None:
    """Create all tables and run lightweight migrations."""
    from sqlalchemy import inspect, text
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)

    # Migration: add feedback column to analyses if missing (SQLite only)
    if DB_URL.startswith("sqlite"):
        inspector = inspect(engine)
        columns = {c["name"] for c in inspector.get_columns("analyses")}
        if "feedback" not in columns:
            with engine.begin() as connection:
                connection.execute(text("ALTER TABLE analyses ADD COLUMN feedback INTEGER"))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
