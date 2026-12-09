
from sqlalchemy import (
    Column,
    String,
    Integer,
    DateTime,
    ForeignKey,
    JSON,
    func
)

from sqlalchemy.orm import relationship

from backend.database.connection import Base


class Dataset(Base):

    __tablename__ = "datasets"

    id = Column(
        String(36),
        primary_key=True,
        index=True
    )

    filename = Column(
        String(255),
        nullable=False
    )

    file_path = Column(
        String(1000),
        nullable=False
    )

    cleaned_file_path = Column(
        String(1000),
        nullable=True
    )

    row_count = Column(
        Integer,
        nullable=False
    )

    column_count = Column(
        Integer,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    # One dataset can have multiple analysis records
    analyses = relationship(
        "AnalysisHistory",
        back_populates="dataset",
        cascade="all, delete-orphan"
    )


class AnalysisHistory(Base):

    __tablename__ = "analysis_history"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
        autoincrement=True
    )

    dataset_id = Column(
        String(36),
        ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    analysis_type = Column(
        String(50),
        nullable=False
    )

    result = Column(
        JSON,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    dataset = relationship(
        "Dataset",
        back_populates="analyses"
    )
