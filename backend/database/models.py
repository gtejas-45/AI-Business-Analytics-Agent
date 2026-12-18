"""
Database ORM Models for InsightForge AI.

Defines tables for:
1. User: Authentication, role ('user' or 'admin'), purpose of use, and preferences.
2. Dataset: Uploaded and cleaned dataset metadata, scoped to a user.
3. AnalysisHistory: Full analytical results (profiling, cleaning, EDA, KPIs, AI Q&A, ML) scoped to a user.
4. ActivityLog: Privacy-preserving audit trail for Admin monitoring (tracks actions, agents used,
   analysis types, and user purpose WITHOUT storing private dataset contents or personal chat text).
"""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    func,
)
from sqlalchemy.orm import relationship

from backend.database.connection import Base


class User(Base):
    """Registered platform user (standard user or administrator)."""

    __tablename__ = "users"

    id = Column(String(36), primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")  # 'user' or 'admin'
    purpose = Column(String(255), nullable=False, default="Business Analytics")
    organization = Column(String(255), nullable=True)
    preferences = Column(JSON, nullable=True, default=dict)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    # Relationships: deleting a user removes their private datasets and analysis history
    datasets = relationship(
        "Dataset",
        back_populates="owner",
        cascade="all, delete-orphan",
    )
    analyses = relationship(
        "AnalysisHistory",
        back_populates="owner",
        cascade="all, delete-orphan",
    )


class Dataset(Base):
    """Metadata for an uploaded dataset and its cleaned CSV derivative."""

    __tablename__ = "datasets"

    id = Column(String(36), primary_key=True, index=True)
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    filename = Column(String(255), nullable=False)
    file_path = Column(String(1000), nullable=False)
    cleaned_file_path = Column(String(1000), nullable=True)
    row_count = Column(Integer, nullable=False)
    column_count = Column(Integer, nullable=False)
    cleaning_summary = Column(JSON, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    owner = relationship("User", back_populates="datasets")

    # One dataset can have multiple analysis records
    analyses = relationship(
        "AnalysisHistory",
        back_populates="dataset",
        cascade="all, delete-orphan",
    )


class AnalysisHistory(Base):
    """Full stored outputs from profiling, cleaning, EDA, KPIs, AI Analyst, and ML models."""

    __tablename__ = "analysis_history"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    dataset_id = Column(
        String(36),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    analysis_type = Column(String(50), nullable=False, index=True)
    result = Column(JSON, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    owner = relationship("User", back_populates="analyses")
    dataset = relationship("Dataset", back_populates="analyses")


class ActivityLog(Base):
    """
    Privacy-preserving platform activity log for Admin visibility.

    Records which user performed what action, their stated purpose, which AI agents or ML engines
    ran, LLM vs rule-based mode, and execution duration — NEVER storing raw dataset rows,
    user passwords, or personal chat queries/answers.
    """

    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        String(36),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    user_name = Column(String(120), nullable=True)
    user_email_masked = Column(String(255), nullable=True)
    user_purpose = Column(String(255), nullable=True)
    action = Column(String(80), nullable=False, index=True)
    analysis_type = Column(String(80), nullable=True)
    agents_used = Column(JSON, nullable=True)
    llm_mode = Column(String(40), nullable=True)
    status = Column(String(30), nullable=False, default="success")
    execution_time_seconds = Column(Float, nullable=True)
    meta = Column(JSON, nullable=True)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
