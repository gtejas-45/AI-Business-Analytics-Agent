"""
Database connection, session management, safe schema migration, and admin seeding.
"""

import os
from pathlib import Path
from uuid import uuid4

from dotenv import load_dotenv
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker


# Find the project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Load environment variables from the project root
load_dotenv(PROJECT_ROOT / ".env")

# Read database URL
DATABASE_URL = os.getenv("DATABASE_URL")

if not DATABASE_URL:
    raise ValueError(
        "DATABASE_URL is missing. Check your project .env file."
    )


# Create database engine
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=False,
)


# Create database sessions
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


# Base class for database models
Base = declarative_base()


def get_db():
    """Provide a database session to API endpoints."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _apply_safe_column_migrations():
    """
    Add newly introduced columns to pre-existing tables without dropping data.
    Works across both PostgreSQL and SQLite (used in tests).
    """
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    migrations = {
        "datasets": [
            ("user_id", "VARCHAR(36)"),
            ("cleaning_summary", "JSON"),
        ],
        "analysis_history": [
            ("user_id", "VARCHAR(36)"),
        ],
    }

    with engine.begin() as conn:
        for table_name, columns in migrations.items():
            if table_name not in existing_tables:
                continue
            existing_cols = {col["name"] for col in inspector.get_columns(table_name)}
            for col_name, col_type in columns:
                if col_name not in existing_cols:
                    # SQLite uses TEXT/JSON; PostgreSQL supports VARCHAR(36)/JSON
                    conn.execute(
                        text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}")
                    )


def _seed_default_admin():
    """
    Ensure at least one administrator account exists so the Admin Portal
    is immediately accessible after startup.
    """
    from backend.auth.security import hash_password
    from backend.database.models import User

    admin_email = os.getenv("ADMIN_EMAIL", "admin@insightforge.ai").strip().lower()
    admin_password = os.getenv("ADMIN_PASSWORD", "Admin@123")

    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.role == "admin").first()
        if existing_admin is None:
            admin_user = User(
                id=str(uuid4()),
                full_name="InsightForge Admin",
                email=admin_email,
                password_hash=hash_password(admin_password),
                role="admin",
                purpose="Platform Administration & Monitoring",
                organization="InsightForge AI",
                preferences={"dark_mode": False, "default_use_llm": True},
                is_active=True,
            )
            db.add(admin_user)
            db.commit()
    except Exception as exc:
        db.rollback()
        print(f"Admin seeding skipped: {exc}")
    finally:
        db.close()


def init_db():
    """Create database tables, apply incremental column migrations, and seed default admin."""
    from backend.database import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _apply_safe_column_migrations()
    _seed_default_admin()

    print("Database tables initialized successfully.")
