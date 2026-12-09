
import os

from pathlib import Path
from dotenv import load_dotenv

from sqlalchemy import create_engine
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
    echo=False
)


# Create database sessions
SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False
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


def init_db():
    """Create database tables from registered models."""

    from backend.database import models

    Base.metadata.create_all(bind=engine)

    print("Database tables created successfully.")
