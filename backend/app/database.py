from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from app.config import settings
import os

_url = settings.DATABASE_URL
_is_sqlite = _url.startswith("sqlite")

if _is_sqlite:
    # Ensure the directory exists for SQLite file
    db_path = _url.replace("sqlite:///", "")
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    engine = create_engine(
        _url,
        connect_args={"check_same_thread": False},
        echo=False,
    )
else:
    # PostgreSQL — use connection pooling
    engine = create_engine(
        _url,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        echo=False,
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from app.models import db_models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _migrate_columns()


def _migrate_columns():
    """Add new columns to existing tables without dropping data."""
    from sqlalchemy import text, inspect
    migrations = {
        "validation_cases": [
            ("reasoning_summary", "TEXT"),
            ("location",          "VARCHAR(255)"),
            ("is_duplicate",      "BOOLEAN DEFAULT FALSE"),
            ("duplicate_of",      "VARCHAR(36)"),
            ("submitted_by",      "VARCHAR(36)"),
            ("client_org",        "VARCHAR(255)"),
        ],
        "users": [
            ("product",    "VARCHAR(50)"),
            ("client_org", "VARCHAR(255)"),
        ],
    }
    try:
        with engine.connect() as conn:
            insp = inspect(engine)
            for table, cols in migrations.items():
                try:
                    existing = {c["name"] for c in insp.get_columns(table)}
                except Exception:
                    continue
                for col, col_type in cols:
                    if col not in existing:
                        conn.execute(text(f"ALTER TABLE {table} ADD COLUMN {col} {col_type}"))
            conn.commit()
    except Exception:
        pass
