"""
API Routes for InsightForge AI.

Includes:
- Email + Password Authentication (Register, Login, Profile/Settings, Change Password)
- Privacy-Preserving Admin Portal (Users summary, Agent & Analysis metrics, Activity Audit Logs)
- User-Scoped Dataset Management (Upload, List, Preview, Profile, Delete with disk cleanup)
- Dedicated Data Cleaning Studio (Groq AI Auto-Cleaning + Automatic Rule-Based Fallback)
- Exploratory Data Analysis & Interactive Charts
- Smart KPI Engine with Groq Semantic Mapping & Proper Formatting
- Multi-Agent AI Business Analyst Chatbot (Direct Dataset-Grounded Q&A + Groq Fallback)
- ML Prediction Studio (Correlation Analysis, 9 Regression + 8 Classification Models, Live Predict, Forecast, Segment, Anomalies)
- Executive Report Exports (CSV, Excel, PDF) & Full History CRUD
"""

from collections import Counter
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
import shutil
import time
from typing import Optional
from uuid import uuid4

import numpy as np
import pandas as pd
from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    HTTPException,
    Query,
    UploadFile,
)
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from backend.agents.ml_prediction_agent import run_ml_prediction_agent
from backend.agents.workflow import run_business_workflow
from backend.auth.security import (
    OWNER_ADMIN_EMAILS,
    create_access_token,
    get_current_admin,
    get_current_user,
    hash_password,
    mask_email,
    verify_password,
)
from backend.data_engine.cleaning import clean_dataset
from backend.data_engine.eda import detect_column_types, run_eda
from backend.data_engine.kpi_engine import run_kpi_engine
from backend.data_engine.profiling import profile_dataset
from backend.data_engine.report_generator import (
    generate_csv_bytes,
    generate_excel_bytes,
    generate_pdf_bytes,
)
from backend.database.connection import get_db
from backend.database.models import ActivityLog, AnalysisHistory, Dataset, User
from backend.database.sql_engine import execute_read_only_query
from backend.ml_engine.advanced_ml import (
    analyze_target_correlations,
    compare_prediction_models,
    forecast_metric,
    predict_single_record,
    segment_records,
)
from backend.ml_engine.anomaly_detection import detect_anomalies
from backend.ml_engine.task_detector import suggest_task_type
from backend.ml_engine.trainer import MODEL_CATALOG, MODEL_DIR


router = APIRouter(prefix="/api", tags=["InsightForge AI"])

PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOAD_DIR = PROJECT_ROOT / "datasets" / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
MAX_FILE_SIZE = 20 * 1024 * 1024


# =====================================================
# REQUEST SCHEMAS
# =====================================================

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=4, max_length=255)
    password: str = Field(min_length=6, max_length=128)
    purpose: str = Field(default="Business Analytics", min_length=2, max_length=255)
    organization: Optional[str] = Field(default=None, max_length=255)


class LoginRequest(BaseModel):
    email: str = Field(min_length=4, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    purpose: Optional[str] = Field(default=None, min_length=2, max_length=255)
    organization: Optional[str] = Field(default=None, max_length=255)
    preferences: Optional[dict] = None


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=6, max_length=128)


class CleanRequest(BaseModel):
    use_ai: bool = False
    handle_outliers: bool = True
    outlier_strategy: str = "cap"


class KPIRequest(BaseModel):
    semantic_mapping: dict[str, str] = Field(default_factory=dict)
    use_ai: bool = False


class SQLRequest(BaseModel):
    query: str


class AIAnalysisRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    enable_llm_agents: bool = False
    semantic_mapping: dict[str, str] = Field(default_factory=dict)
    target_column: str | None = None
    task_type: str | None = None
    feature_columns: list[str] | None = None
    confirm_task: bool = False
    metric_column: str | None = None
    group_columns: list[str] | None = None
    date_column: str | None = None
    conversation_history: list[dict] = Field(default_factory=list)


class MLSuggestRequest(BaseModel):
    target_column: str


class MLCorrelationRequest(BaseModel):
    target_column: str
    task_type: str | None = None


class MLTrainRequest(BaseModel):
    target_column: str
    task_type: str | None = None
    model_name: str | None = None
    feature_columns: list[str] | None = None
    test_size: float = 0.2
    compare_all: bool = False
    candidate_models: list[str] | None = None


class MLPredictRequest(BaseModel):
    model_name: str
    input_data: dict


class MLForecastRequest(BaseModel):
    date_column: str
    metric_column: str
    periods: int = 6
    frequency: str = "MS"


class MLSegmentRequest(BaseModel):
    feature_columns: list[str] | None = None
    n_clusters: int = 3


class MLAnomalyRequest(BaseModel):
    feature_columns: list[str] | None = None
    contamination: float = 0.05


class ChartDataRequest(BaseModel):
    chart_type: str = "bar"
    x_column: str
    y_column: str | None = None
    aggregation: str = "sum"
    limit: int = 15


# =====================================================
# SHARED SERIALIZATION, STORAGE & AUDIT HELPERS
# =====================================================

def make_json_safe(value):
    """Recursively convert Pandas/NumPy objects into JSON-serializable Python types."""
    if isinstance(value, pd.DataFrame):
        return value.to_dict(orient="records")
    if isinstance(value, pd.Series):
        return value.to_dict()
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, dict):
        return {str(key): make_json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [make_json_safe(item) for item in value]
    if isinstance(value, np.generic):
        return make_json_safe(value.item())
    if value is None or value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def _serialize_user(user: User) -> dict:
    """Return safe user profile dict (never includes password_hash)."""
    return {
        "id": user.id,
        "full_name": user.full_name,
        "email": user.email,
        "role": user.role,
        "purpose": user.purpose,
        "organization": user.organization,
        "preferences": user.preferences or {"dark_mode": False, "default_use_llm": False},
        "created_at": user.created_at.isoformat() if user.created_at else None,
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
    }


def log_user_activity(
    db: Session,
    user: User,
    action: str,
    analysis_type: str | None = None,
    agents_used: list[str] | None = None,
    llm_mode: str | None = None,
    status_str: str = "success",
    execution_time_seconds: float | None = None,
    meta: dict | None = None,
):
    """
    Record a privacy-preserving activity log for Admin monitoring.
    Stores ONLY high-level operational telemetry (action, agents, analysis type,
    purpose, dimensions) — NEVER raw dataset rows, chat prompts, or private outputs.
    """
    try:
        entry = ActivityLog(
            user_id=user.id,
            user_name=user.full_name,
            user_email_masked=mask_email(user.email),
            user_purpose=user.purpose,
            action=action,
            analysis_type=analysis_type,
            agents_used=agents_used or [],
            llm_mode=llm_mode,
            status=status_str,
            execution_time_seconds=execution_time_seconds,
            meta=make_json_safe(meta or {}),
        )
        db.add(entry)
        db.commit()
    except Exception:
        db.rollback()


def read_uploaded_dataset(filename: str, content: bytes) -> pd.DataFrame:
    """Parse uploaded CSV or Excel bytes with multi-encoding fallback."""
    extension = Path(filename).suffix.lower()
    if extension == ".csv":
        for encoding in ["utf-8", "utf-8-sig", "cp1252", "latin1"]:
            try:
                return pd.read_csv(BytesIO(content), encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise ValueError("Unable to decode CSV file.")
    elif extension in [".xlsx", ".xls"]:
        return pd.read_excel(BytesIO(content))
    else:
        raise ValueError("Only CSV, XLSX and XLS files are supported.")


def get_dataset_record(dataset_id: str, db: Session, current_user: User) -> Dataset:
    """Fetch a dataset and verify that it belongs to the current user (or admin)."""
    dataset = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if dataset is None:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    if dataset.user_id and dataset.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="You do not have permission to access this dataset.")
    return dataset


def load_dataset_from_record(dataset: Dataset, use_cleaned: bool = False) -> pd.DataFrame:
    """Load raw or cleaned DataFrame from disk for a verified Dataset record."""
    if use_cleaned and dataset.cleaned_file_path:
        file_path = Path(dataset.cleaned_file_path)
    else:
        file_path = Path(dataset.file_path)

    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Dataset file not found on disk.")

    if file_path.suffix.lower() == ".csv":
        for encoding in ["utf-8", "utf-8-sig", "cp1252", "latin1"]:
            try:
                return pd.read_csv(file_path, encoding=encoding)
            except UnicodeDecodeError:
                continue
        raise HTTPException(status_code=400, detail="Unable to decode CSV file.")
    elif file_path.suffix.lower() in [".xlsx", ".xls"]:
        return pd.read_excel(file_path)

    raise HTTPException(status_code=400, detail="Unsupported stored file format.")


def save_analysis_history(
    db: Session,
    dataset_id: str,
    analysis_type: str,
    result: dict,
    user_id: str | None = None,
):
    """Persist full analysis result to AnalysisHistory scoped to the user."""
    safe_result = make_json_safe(result)
    history = AnalysisHistory(
        user_id=user_id,
        dataset_id=dataset_id,
        analysis_type=analysis_type,
        result=safe_result,
    )
    db.add(history)
    db.commit()
    return safe_result


# =====================================================
# AUTHENTICATION & USER SETTINGS ROUTES
# =====================================================

@router.post("/auth/register")
def register_user(request: RegisterRequest, db: Session = Depends(get_db)):
    """Create a new user account with email, password, and platform purpose."""
    email_norm = request.email.strip().lower()
    if "@" not in email_norm or "." not in email_norm.split("@")[-1]:
        raise HTTPException(status_code=400, detail="Please enter a valid email address.")

    existing = db.query(User).filter(User.email == email_norm).first()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    role = "admin" if email_norm in OWNER_ADMIN_EMAILS else "user"
    user = User(
        id=str(uuid4()),
        full_name=request.full_name.strip(),
        email=email_norm,
        password_hash=hash_password(request.password),
        role=role,
        purpose=request.purpose.strip(),
        organization=request.organization.strip() if request.organization else None,
        preferences={"dark_mode": False, "default_use_llm": False},
        is_active=True,
        last_login_at=datetime.now(timezone.utc),
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    log_user_activity(
        db, user,
        action="user_register",
        analysis_type="auth",
        llm_mode="none",
        meta={"role": user.role},
    )

    token = create_access_token(user.id, user.email, user.role)
    return {
        "message": "Account created successfully.",
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.post("/auth/login")
def login_user(request: LoginRequest, db: Session = Depends(get_db)):
    """Authenticate an existing user by email and password."""
    email_norm = request.email.strip().lower()
    user = db.query(User).filter(User.email == email_norm).first()
    if user is None or not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="This account has been deactivated.")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)

    log_user_activity(
        db, user,
        action="user_login",
        analysis_type="auth",
        llm_mode="none",
    )

    token = create_access_token(user.id, user.email, user.role)
    return {
        "message": "Signed in successfully.",
        "access_token": token,
        "token_type": "bearer",
        "user": _serialize_user(user),
    }


@router.get("/auth/me")
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return authenticated user profile and personal workspace counts."""
    datasets_count = db.query(Dataset).filter(Dataset.user_id == current_user.id).count()
    analyses_count = db.query(AnalysisHistory).filter(AnalysisHistory.user_id == current_user.id).count()
    return {
        "user": _serialize_user(current_user),
        "stats": {
            "datasets_count": datasets_count,
            "analyses_count": analyses_count,
        },
    }


@router.put("/auth/me")
def update_my_profile(
    request: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update current user's name, purpose, organization, or UI preferences (dark mode, AI toggle)."""
    if request.full_name is not None:
        current_user.full_name = request.full_name.strip()
    if request.purpose is not None:
        current_user.purpose = request.purpose.strip()
    if request.organization is not None:
        current_user.organization = request.organization.strip() or None
    if request.preferences is not None:
        merged = dict(current_user.preferences or {})
        merged.update(request.preferences)
        current_user.preferences = merged

    db.commit()
    db.refresh(current_user)
    return {
        "message": "Profile and settings updated.",
        "user": _serialize_user(current_user),
    }


@router.post("/auth/change-password")
def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Change password after verifying the current password."""
    if not verify_password(request.current_password, current_user.password_hash):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    current_user.password_hash = hash_password(request.new_password)
    db.commit()
    log_user_activity(db, current_user, action="password_changed", analysis_type="auth")
    return {"message": "Password updated successfully."}


# =====================================================
# ADMIN PORTAL ROUTES (PRIVACY-PRESERVING MONITORING)
# =====================================================

@router.get("/admin/overview")
def get_admin_overview(
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Aggregate platform telemetry for Admin:
    Shows user totals, agent usage counts, analysis type breakdowns, and user purposes
    WITHOUT exposing any user's private dataset rows or chat text.
    """
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active.is_(True)).count()
    total_datasets = db.query(Dataset).count()
    total_analyses = db.query(AnalysisHistory).count()

    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(500).all()
    agent_counter: Counter = Counter()
    analysis_counter: Counter = Counter()
    llm_mode_counter: Counter = Counter()

    for log in logs:
        for ag in (log.agents_used or []):
            agent_counter[str(ag)] += 1
        if log.analysis_type and log.analysis_type != "auth":
            analysis_counter[str(log.analysis_type)] += 1
        if log.llm_mode and log.llm_mode != "none":
            llm_mode_counter[str(log.llm_mode)] += 1

    purpose_rows = db.query(User.purpose, func.count(User.id)).group_by(User.purpose).all()
    purpose_breakdown = [
        {"purpose": p or "Unspecified", "users": int(cnt)}
        for p, cnt in purpose_rows
    ]

    return {
        "metrics": {
            "total_users": total_users,
            "active_users": active_users,
            "total_datasets": total_datasets,
            "total_analyses": total_analyses,
            "total_logged_events": len(logs),
        },
        "agent_usage": [
            {"agent": name, "count": count}
            for name, count in agent_counter.most_common(15)
        ],
        "analysis_breakdown": [
            {"analysis_type": name, "count": count}
            for name, count in analysis_counter.most_common(15)
        ],
        "llm_mode_breakdown": dict(llm_mode_counter),
        "purpose_breakdown": purpose_breakdown,
    }


@router.get("/admin/users")
def list_admin_users(
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """List registered users with their stated purpose and activity volume (no passwords/raw data)."""
    users = db.query(User).order_by(User.created_at.desc()).all()
    ds_counts = dict(db.query(Dataset.user_id, func.count(Dataset.id)).group_by(Dataset.user_id).all())
    an_counts = dict(db.query(AnalysisHistory.user_id, func.count(AnalysisHistory.id)).group_by(AnalysisHistory.user_id).all())

    return {
        "users": [
            {
                "id": u.id,
                "full_name": u.full_name,
                "email_masked": mask_email(u.email),
                "role": u.role,
                "purpose": u.purpose,
                "organization": u.organization,
                "is_active": u.is_active,
                "datasets_count": int(ds_counts.get(u.id, 0)),
                "analyses_count": int(an_counts.get(u.id, 0)),
                "created_at": u.created_at.isoformat() if u.created_at else None,
                "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            }
            for u in users
        ]
    }


@router.get("/admin/activity-logs")
def list_admin_activity_logs(
    action: str | None = Query(default=None),
    llm_mode: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    admin_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """
    Return privacy-preserving activity logs showing what actions, agents, and analyses
    users ran without exposing private dataset contents or personal chat prompts.
    """
    query = db.query(ActivityLog)
    if action:
        query = query.filter(ActivityLog.action == action)
    if llm_mode:
        query = query.filter(ActivityLog.llm_mode == llm_mode)

    rows = query.order_by(ActivityLog.created_at.desc()).limit(limit).all()
    return {
        "logs": [
            {
                "id": row.id,
                "user_id": row.user_id,
                "user_name": row.user_name,
                "user_email_masked": row.user_email_masked,
                "user_purpose": row.user_purpose,
                "action": row.action,
                "analysis_type": row.analysis_type,
                "agents_used": row.agents_used or [],
                "llm_mode": row.llm_mode,
                "status": row.status,
                "execution_time_seconds": row.execution_time_seconds,
                "meta": row.meta or {},
                "created_at": row.created_at.isoformat() if row.created_at else None,
            }
            for row in rows
        ]
    }


# =====================================================
# DATASET UPLOAD, PREVIEW, PROFILE, CLEANING & DELETE
# =====================================================

@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a CSV/Excel dataset scoped to the authenticated user."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is missing.")

    content = await file.read(MAX_FILE_SIZE + 1)
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File size exceeds 20 MB.")

    try:
        filename = Path(file.filename).name
        df = read_uploaded_dataset(filename, content)

        if df.empty:
            raise ValueError("Dataset is empty.")
        if len(df.columns) == 0:
            raise ValueError("Dataset has no columns.")
        if not df.columns.is_unique:
            raise ValueError("Duplicate column names found.")

        dataset_id = str(uuid4())
        extension = Path(filename).suffix.lower()
        stored_path = UPLOAD_DIR / f"{dataset_id}{extension}"
        stored_path.write_bytes(content)

        dataset = Dataset(
            id=dataset_id,
            user_id=current_user.id,
            filename=filename,
            file_path=str(stored_path),
            row_count=len(df),
            column_count=len(df.columns),
        )
        db.add(dataset)
        db.commit()
        db.refresh(dataset)

        log_user_activity(
            db, current_user,
            action="dataset_upload",
            analysis_type="upload",
            llm_mode="none",
            meta={"rows": int(len(df)), "columns": int(len(df.columns)), "ext": extension},
        )

        return {
            "message": "Dataset uploaded and saved successfully.",
            "dataset_id": dataset.id,
            "filename": dataset.filename,
            "rows": dataset.row_count,
            "columns": dataset.column_count,
            "column_names": df.columns.tolist(),
        }

    except HTTPException:
        raise
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Upload failed: {str(error)}")


@router.get("/datasets")
def list_datasets(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List datasets belonging to the authenticated user."""
    datasets = (
        db.query(Dataset)
        .filter(Dataset.user_id == current_user.id)
        .order_by(Dataset.created_at.desc())
        .all()
    )
    return {
        "datasets": [
            {
                "dataset_id": item.id,
                "filename": item.filename,
                "rows": item.row_count,
                "columns": item.column_count,
                "is_cleaned": bool(item.cleaned_file_path),
                "cleaning_summary": item.cleaning_summary,
                "created_at": item.created_at.isoformat(),
            }
            for item in datasets
        ]
    }


@router.get("/datasets/{dataset_id}/preview")
def preview_dataset(
    dataset_id: str,
    version: str = Query(default="active", pattern="^(active|raw|cleaned)$"),
    limit: int = Query(default=25, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Preview sample rows of a stored dataset (raw or cleaned version)."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    use_cleaned = version == "cleaned" or (version == "active" and bool(dataset.cleaned_file_path))
    df = load_dataset_from_record(dataset, use_cleaned=use_cleaned)
    preview_df = df.head(limit).astype(object).where(pd.notna(df.head(limit)), None)
    return {
        "dataset_id": dataset_id,
        "filename": dataset.filename,
        "version_loaded": "cleaned" if (use_cleaned and dataset.cleaned_file_path) else "raw",
        "has_cleaned_version": bool(dataset.cleaned_file_path),
        "total_rows": int(len(df)),
        "total_columns": int(len(df.columns)),
        "columns": df.columns.tolist(),
        "rows": make_json_safe(preview_df.to_dict(orient="records")),
    }


@router.delete("/datasets/{dataset_id}")
def delete_dataset(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a dataset, its cascading history, saved CSV files, EDA charts, and trained ML models."""
    dataset = get_dataset_record(dataset_id, db, current_user)

    # Remove disk artifacts safely
    for path_str in [dataset.file_path, dataset.cleaned_file_path]:
        if path_str:
            p = Path(path_str)
            if p.is_file():
                p.unlink(missing_ok=True)

    eda_dir = PROJECT_ROOT / "reports" / "eda" / dataset_id
    if eda_dir.exists():
        shutil.rmtree(eda_dir, ignore_errors=True)

    model_dir = MODEL_DIR / dataset_id
    if model_dir.exists():
        shutil.rmtree(model_dir, ignore_errors=True)

    db.delete(dataset)
    db.commit()

    log_user_activity(
        db, current_user,
        action="dataset_delete",
        analysis_type="storage",
        llm_mode="none",
        meta={"dataset_id": dataset_id},
    )
    return {"message": "Dataset and associated files deleted successfully.", "dataset_id": dataset_id}


@router.get("/datasets/{dataset_id}/profile")
def get_profile(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate and persist a full structural & data quality profile for a dataset."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset)

    try:
        t0 = time.perf_counter()
        report = profile_dataset(df)
        safe_report = save_analysis_history(
            db, dataset_id, "profile", report, user_id=current_user.id
        )
        log_user_activity(
            db, current_user,
            action="dataset_profile",
            analysis_type="profile",
            agents_used=["profiling_engine"],
            llm_mode="rule_based",
            execution_time_seconds=round(time.perf_counter() - t0, 2),
            meta={"rows": int(len(df)), "columns": int(len(df.columns))},
        )
        return {"dataset_id": dataset_id, "profile_report": safe_report}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Profiling failed: {str(error)}")


@router.post("/datasets/{dataset_id}/clean")
def clean_uploaded_dataset(
    dataset_id: str,
    request: CleanRequest | None = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Clean a dataset using either Groq AI Auto-Cleaning (`use_ai=True`) with
    automatic rule-based fallback, or the built-in statistical cleaning engine.
    """
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset)
    opts = request or CleanRequest()

    try:
        t0 = time.perf_counter()
        cleaned_df, cleaning_report = clean_dataset(
            df.copy(deep=True),
            use_ai=opts.use_ai,
            handle_outliers=opts.handle_outliers,
            outlier_strategy=opts.outlier_strategy,
        )

        cleaned_path = UPLOAD_DIR / f"{dataset_id}_cleaned.csv"
        cleaned_df.to_csv(cleaned_path, index=False, encoding="utf-8-sig")

        dataset.cleaned_file_path = str(cleaned_path)
        dataset.cleaning_summary = make_json_safe({
            "mode_used": cleaning_report.get("mode_used"),
            "duplicates_removed": cleaning_report.get("duplicates_removed"),
            "outliers_capped": sum(v["count"] for v in (cleaning_report.get("outliers_handled") or {}).values()),
            "missing_filled": sum(v["count"] for v in (cleaning_report.get("missing_values_filled") or {}).values()),
            "cleaned_rows": len(cleaned_df),
            "cleaned_columns": len(cleaned_df.columns),
        })
        db.commit()

        result = {
            "cleaning_report": cleaning_report,
            "remaining_missing_values": cleaned_df.isnull().sum(),
            "cleaned_rows": len(cleaned_df),
            "cleaned_columns": len(cleaned_df.columns),
        }

        safe_result = save_analysis_history(
            db, dataset_id, "cleaning", result, user_id=current_user.id
        )

        mode_used = cleaning_report.get("mode_used", "rule_based")
        log_user_activity(
            db, current_user,
            action="data_cleaning",
            analysis_type="cleaning",
            agents_used=["groq_ai_cleaner" if mode_used == "groq_ai" else "rule_based_cleaner"],
            llm_mode=mode_used,
            execution_time_seconds=round(time.perf_counter() - t0, 2),
            meta=dataset.cleaning_summary,
        )

        return {
            "message": "Dataset cleaned and saved successfully.",
            "dataset_id": dataset_id,
            "result": safe_result,
        }
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Cleaning failed: {str(error)}")


# =====================================================
# EDA & VISUALIZATION ROUTES
# =====================================================

@router.get("/datasets/{dataset_id}/eda")
def get_eda(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run Exploratory Data Analysis and generate visual charts."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)

    try:
        t0 = time.perf_counter()
        output_dir = PROJECT_ROOT / "reports" / "eda" / dataset_id
        report = run_eda(df.copy(deep=True), output_dir=output_dir)
        safe_report = save_analysis_history(
            db, dataset_id, "eda", report, user_id=current_user.id
        )
        log_user_activity(
            db, current_user,
            action="eda_run",
            analysis_type="eda",
            agents_used=["eda_engine", "visualization_engine"],
            llm_mode="rule_based",
            execution_time_seconds=round(time.perf_counter() - t0, 2),
            meta={"charts_generated": len(safe_report.get("generated_charts", []))},
        )
        return {
            "message": "EDA completed successfully.",
            "dataset_id": dataset_id,
            "eda_report": safe_report,
        }
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"EDA failed: {str(error)}")


@router.get("/datasets/{dataset_id}/eda/charts/{filename}")
def get_eda_chart(
    dataset_id: str,
    filename: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Serve a generated EDA PNG chart after verifying dataset ownership."""
    get_dataset_record(dataset_id, db, current_user)

    if Path(filename).name != filename or not filename.lower().endswith(".png"):
        raise HTTPException(status_code=400, detail="Invalid chart filename.")

    output_dir = (PROJECT_ROOT / "reports" / "eda" / dataset_id).resolve()
    chart_path = (output_dir / filename).resolve()

    if chart_path.parent != output_dir:
        raise HTTPException(status_code=400, detail="Invalid chart path.")
    if not chart_path.is_file():
        raise HTTPException(status_code=404, detail="EDA chart not found. Run EDA first.")

    return FileResponse(path=str(chart_path), media_type="image/png", filename=filename)


# =====================================================
# SMART KPI ENGINE ROUTE
# =====================================================

@router.post("/datasets/{dataset_id}/kpis")
def get_kpis(
    dataset_id: str,
    request: KPIRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Calculate formatted Business & General KPIs with optional Groq AI semantic mapping."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)

    try:
        t0 = time.perf_counter()
        report = run_kpi_engine(
            df.copy(deep=True),
            semantic_mapping=request.semantic_mapping,
            use_ai=request.use_ai,
        )
        safe_report = save_analysis_history(
            db, dataset_id, "kpis", report, user_id=current_user.id
        )
        log_user_activity(
            db, current_user,
            action="kpi_calculation",
            analysis_type="kpis",
            agents_used=["kpi_engine", "groq_semantic_mapper"] if report.get("ai_mode") == "groq_ai" else ["kpi_engine"],
            llm_mode=report.get("ai_mode", "rule_based"),
            execution_time_seconds=round(time.perf_counter() - t0, 2),
            meta={"kpis_computed": len(safe_report.get("formatted_kpis", []))},
        )
        return {
            "message": "KPI calculation completed.",
            "dataset_id": dataset_id,
            "kpi_report": safe_report,
        }
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"KPI calculation failed: {str(error)}")


# =====================================================
# AI BUSINESS ANALYST ENDPOINT (DIRECT Q&A)
# =====================================================

@router.post("/datasets/{dataset_id}/analyze")
def analyze_dataset_with_ai(
    dataset_id: str,
    request: AIAnalysisRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run the multi-agent AI Business Analyst workflow grounded strictly in the dataset."""
    question = request.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Please enter a business question.")

    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)

    if df.empty:
        raise HTTPException(status_code=400, detail="The selected dataset is empty.")

    requested_columns = []
    if request.metric_column:
        requested_columns.append(request.metric_column)
    if request.target_column:
        requested_columns.append(request.target_column)
    if request.date_column:
        requested_columns.append(request.date_column)
    if request.group_columns:
        requested_columns.extend(request.group_columns)
    if request.feature_columns:
        requested_columns.extend(request.feature_columns)

    invalid_columns = [col for col in requested_columns if col not in df.columns]
    if invalid_columns:
        raise HTTPException(
            status_code=400,
            detail={
                "message": "One or more selected columns do not exist.",
                "invalid_columns": invalid_columns,
                "available_columns": df.columns.tolist(),
            },
        )

    try:
        start_time = time.perf_counter()
        result = run_business_workflow(
            question=question,
            df=df.copy(deep=True),
            thread_id=f"ai-analyst-{uuid4()}",
            dataset_id=dataset_id,
            target_column=request.target_column,
            task_type=request.task_type,
            feature_columns=request.feature_columns,
            confirm_task=request.confirm_task,
            metric_column=request.metric_column,
            group_columns=request.group_columns,
            date_column=request.date_column,
            enable_llm_agents=request.enable_llm_agents,
            semantic_mapping=request.semantic_mapping,
            database_enabled=False,
            conversation_history=request.conversation_history,
        )
        execution_time = round(time.perf_counter() - start_time, 2)

        safe_result = make_json_safe(result)
        safe_result["execution_time_seconds"] = execution_time

        save_analysis_history(
            db=db,
            dataset_id=dataset_id,
            analysis_type="ai_analysis",
            result=safe_result,
            user_id=current_user.id,
        )

        # Extract concise direct answer from tool_calling / dataset_qa if available
        tc = safe_result.get("tool_calling_result") or {}
        direct_answer = tc.get("answer") or safe_result.get("final_answer", "")
        llm_mode = tc.get("mode") or ("groq_ai" if request.enable_llm_agents else "rule_based")

        log_user_activity(
            db, current_user,
            action="ai_analysis",
            analysis_type="ai_qa",
            agents_used=safe_result.get("executed_agents", []),
            llm_mode=llm_mode,
            status_str=safe_result.get("status", "success"),
            execution_time_seconds=execution_time,
            meta={"rows": int(df.shape[0]), "columns": int(df.shape[1])},
        )

        return {
            "message": "AI analysis workflow completed.",
            "dataset_id": dataset_id,
            "dataset_name": dataset.filename,
            "execution_time_seconds": execution_time,
            "dataset_overview": {
                "rows": int(df.shape[0]),
                "columns": int(df.shape[1]),
                "column_names": df.columns.tolist(),
            },
            "question": question,
            "status": safe_result.get("status", "unknown"),
            "direct_answer": direct_answer,
            "llm_mode": llm_mode,
            "fallback_reason": tc.get("fallback_reason"),
            "answer": safe_result.get("final_answer", "No final answer was generated."),
            "selected_agents": safe_result.get("selected_agents", []),
            "executed_agents": safe_result.get("executed_agents", []),
            "skipped_agents": safe_result.get("skipped_agents", []),
            "errors": safe_result.get("errors", []),
            "agent_results": {
                "data_analyst": safe_result.get("data_analyst_result"),
                "tool_calling": safe_result.get("tool_calling_result"),
                "sql": safe_result.get("sql_result"),
                "ml_prediction": safe_result.get("ml_prediction_result"),
                "root_cause": safe_result.get("root_cause_result"),
                "visualization": safe_result.get("visualization_result"),
                "decision_support": safe_result.get("decision_support_result"),
            },
        }
    except HTTPException:
        raise
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"AI analysis failed: {str(error)}")


# =====================================================
# HEALTH, DASHBOARD STATS & HISTORY MANAGEMENT
# =====================================================

@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Public health check endpoint."""
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ok", "database": "connected", "version": "2.0.0"}
    except Exception as error:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {str(error)}")


@router.get("/dashboard/stats")
def get_dashboard_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return live dashboard KPIs and recent activity scoped to the authenticated user."""
    total_datasets = db.query(Dataset).filter(Dataset.user_id == current_user.id).count()
    cleaned_datasets = (
        db.query(Dataset)
        .filter(Dataset.user_id == current_user.id, Dataset.cleaned_file_path.isnot(None))
        .count()
    )
    total_analyses = db.query(AnalysisHistory).filter(AnalysisHistory.user_id == current_user.id).count()
    ai_insights_count = (
        db.query(AnalysisHistory)
        .filter(
            AnalysisHistory.user_id == current_user.id,
            AnalysisHistory.analysis_type == "ai_analysis",
        )
        .count()
    )
    ml_predictions_count = (
        db.query(AnalysisHistory)
        .filter(
            AnalysisHistory.user_id == current_user.id,
            AnalysisHistory.analysis_type.in_(
                ["ml_prediction", "ml_forecast", "ml_segmentation", "anomaly_detection"]
            ),
        )
        .count()
    )

    recent_rows = (
        db.query(AnalysisHistory, Dataset.filename)
        .join(Dataset, AnalysisHistory.dataset_id == Dataset.id)
        .filter(AnalysisHistory.user_id == current_user.id)
        .order_by(AnalysisHistory.created_at.desc())
        .limit(8)
        .all()
    )

    recent_activity = []
    for item, filename in recent_rows:
        res = item.result if isinstance(item.result, dict) else {}
        summary = (
            res.get("question")
            or res.get("target_column")
            or res.get("metric_column")
            or f"{item.analysis_type.replace('_', ' ').title()} completed"
        )
        recent_activity.append(
            {
                "id": item.id,
                "dataset_id": item.dataset_id,
                "dataset_name": filename,
                "analysis_type": item.analysis_type,
                "summary": str(summary)[:120],
                "created_at": item.created_at.isoformat(),
            }
        )

    return {
        "total_datasets": total_datasets,
        "cleaned_datasets": cleaned_datasets,
        "analyses_completed": total_analyses,
        "ai_insights": ai_insights_count,
        "ml_predictions": ml_predictions_count,
        "recent_activity": recent_activity,
    }


@router.get("/datasets/{dataset_id}/history")
def get_analysis_history(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch analysis history for a specific dataset owned by the user."""
    get_dataset_record(dataset_id, db, current_user)
    history = (
        db.query(AnalysisHistory)
        .filter(
            AnalysisHistory.dataset_id == dataset_id,
            AnalysisHistory.user_id == current_user.id,
        )
        .order_by(AnalysisHistory.created_at.desc())
        .all()
    )
    return {
        "dataset_id": dataset_id,
        "history": [
            {
                "id": item.id,
                "analysis_type": item.analysis_type,
                "result": item.result,
                "created_at": item.created_at.isoformat(),
            }
            for item in history
        ],
    }


@router.get("/history")
def list_all_history(
    dataset_id: str | None = Query(default=None),
    analysis_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List filtered analysis history across the user's datasets."""
    query = (
        db.query(AnalysisHistory, Dataset.filename)
        .join(Dataset, AnalysisHistory.dataset_id == Dataset.id)
        .filter(AnalysisHistory.user_id == current_user.id)
    )
    if dataset_id:
        query = query.filter(AnalysisHistory.dataset_id == dataset_id)
    if analysis_type:
        query = query.filter(AnalysisHistory.analysis_type == analysis_type)

    rows = query.order_by(AnalysisHistory.created_at.desc()).limit(limit).all()
    return {
        "history": [
            {
                "id": item.id,
                "dataset_id": item.dataset_id,
                "dataset_name": filename,
                "analysis_type": item.analysis_type,
                "result": item.result,
                "created_at": item.created_at.isoformat(),
            }
            for item, filename in rows
        ]
    }


@router.delete("/history/{history_id}")
def delete_history_item(
    history_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a single history record belonging to the current user."""
    record = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.id == history_id)
        .first()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="History record not found.")
    if record.user_id and record.user_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to delete this record.")

    db.delete(record)
    db.commit()
    return {"message": "History record deleted.", "id": history_id}


@router.delete("/history")
def clear_user_history(
    dataset_id: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Bulk clear analysis history for the current user (optionally filtered by dataset_id)."""
    query = db.query(AnalysisHistory).filter(AnalysisHistory.user_id == current_user.id)
    if dataset_id:
        query = query.filter(AnalysisHistory.dataset_id == dataset_id)
    deleted_count = query.delete(synchronize_session=False)
    db.commit()
    log_user_activity(
        db, current_user,
        action="history_cleared",
        analysis_type="storage",
        meta={"deleted_count": int(deleted_count)},
    )
    return {"message": f"Cleared {deleted_count} history record(s).", "deleted_count": int(deleted_count)}


@router.post("/sql/query")
def run_sql_query(
    request: SQLRequest,
    current_user: User = Depends(get_current_admin),
    db: Session = Depends(get_db),
):
    """Execute a validated read-only SQL query (Admin only for multi-tenant isolation)."""
    try:
        result = execute_read_only_query(request.query, db)
        return {"message": "Read-only query executed successfully.", "rows": result}
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"SQL query failed: {str(error)}")


# =====================================================
# INTERACTIVE CHARTS & COLUMNS
# =====================================================

@router.get("/datasets/{dataset_id}/columns")
def get_dataset_columns(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return column names, detected types, and sample values."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    detected = detect_column_types(df)

    sample_values = {}
    for col in df.columns:
        samples = df[col].dropna().head(5).tolist()
        sample_values[str(col)] = make_json_safe(samples)

    return {
        "dataset_id": dataset_id,
        "rows": int(len(df)),
        "columns": df.columns.tolist(),
        "detected_columns": detected,
        "sample_values": sample_values,
    }


@router.post("/datasets/{dataset_id}/chart-data")
def get_interactive_chart_data(
    dataset_id: str,
    request: ChartDataRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Aggregate dataset columns into JSON points for InteractiveChart.jsx."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)

    if request.x_column not in df.columns:
        raise HTTPException(status_code=400, detail=f"Column '{request.x_column}' not found.")
    if request.y_column and request.y_column not in df.columns:
        raise HTTPException(status_code=400, detail=f"Column '{request.y_column}' not found.")

    chart_type = request.chart_type.lower()
    limit = max(5, min(request.limit, 100))

    if chart_type == "scatter":
        if not request.y_column:
            raise HTTPException(status_code=400, detail="Y-axis column is required for scatter plots.")
        subset = df[[request.x_column, request.y_column]].copy()
        subset[request.x_column] = pd.to_numeric(subset[request.x_column], errors="coerce")
        subset[request.y_column] = pd.to_numeric(subset[request.y_column], errors="coerce")
        subset = subset.dropna().head(250)
        points = [
            {"x": float(r[request.x_column]), "y": float(r[request.y_column])}
            for _, r in subset.iterrows()
        ]
        return {"chart_type": "scatter", "x_column": request.x_column, "y_column": request.y_column, "points": points}

    if chart_type == "distribution":
        series = pd.to_numeric(df[request.x_column], errors="coerce").dropna()
        if series.empty:
            counts = df[request.x_column].astype(str).value_counts().head(limit)
            points = [{"label": str(k), "value": int(v)} for k, v in counts.items()]
        else:
            counts, edges = np.histogram(series, bins=min(12, max(5, int(np.sqrt(len(series))))))
            points = [
                {
                    "label": f"{round(float(edges[i]), 1)}–{round(float(edges[i + 1]), 1)}",
                    "value": int(counts[i]),
                }
                for i in range(len(counts))
            ]
        return {"chart_type": "distribution", "x_column": request.x_column, "points": points}

    agg = request.aggregation if request.aggregation in {"sum", "mean", "count"} else "sum"
    if agg == "count" or not request.y_column:
        grouped = df[request.x_column].astype(str).value_counts().head(limit)
        points = [{"label": str(k), "value": int(v)} for k, v in grouped.items()]
    else:
        working = df[[request.x_column, request.y_column]].copy()
        working[request.y_column] = pd.to_numeric(working[request.y_column], errors="coerce")
        working = working.dropna(subset=[request.y_column])

        if chart_type == "line":
            parsed_dt = pd.to_datetime(working[request.x_column], errors="coerce")
            if parsed_dt.notna().mean() >= 0.7:
                working["_period"] = parsed_dt.dt.to_period("M").astype(str)
                series = working.groupby("_period")[request.y_column].agg(agg).sort_index()
                points = [{"label": str(k), "value": round(float(v), 2)} for k, v in series.items()]
                return {
                    "chart_type": chart_type,
                    "x_column": request.x_column,
                    "y_column": request.y_column,
                    "aggregation": agg,
                    "points": points,
                }

        series = (
            working.groupby(working[request.x_column].astype(str))[request.y_column]
            .agg(agg)
            .sort_values(ascending=False)
            .head(limit)
        )
        points = [{"label": str(k), "value": round(float(v), 2)} for k, v in series.items()]

    return {
        "chart_type": chart_type,
        "x_column": request.x_column,
        "y_column": request.y_column,
        "aggregation": agg,
        "points": points,
    }


# =====================================================
# MACHINE LEARNING STUDIO ROUTES
# =====================================================

@router.post("/datasets/{dataset_id}/ml/suggest-task")
def suggest_ml_task(
    dataset_id: str,
    request: MLSuggestRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Auto-detect regression vs classification and return model catalog."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    try:
        res = suggest_task_type(df, request.target_column)
        res["model_catalog"] = MODEL_CATALOG
        return make_json_safe(res)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/datasets/{dataset_id}/ml/correlations")
def get_ml_correlations(
    dataset_id: str,
    request: MLCorrelationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Analyze feature-target correlation, mutual information, collinearity, and ID exclusion."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    try:
        task_type = request.task_type
        if not task_type:
            task_type = suggest_task_type(df, request.target_column)["suggested_task_type"]
        report = analyze_target_correlations(df, request.target_column, task_type)
        return make_json_safe(report)
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.post("/datasets/{dataset_id}/ml/train")
def train_ml_model_endpoint(
    dataset_id: str,
    request: MLTrainRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Train a selected model or benchmark all 8–9 candidate algorithms."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)

    try:
        t0 = time.perf_counter()
        task_suggestion = suggest_task_type(df, request.target_column)
        task_type = request.task_type or task_suggestion["suggested_task_type"]

        if request.compare_all:
            comp = compare_prediction_models(
                df=df.copy(deep=True),
                dataset_id=dataset_id,
                target_column=request.target_column,
                task_type=task_type,
                feature_columns=request.feature_columns,
                test_size=request.test_size,
                candidate_models=request.candidate_models,
            )
            best_name = comp["best_model_name"]
            ml_result = run_ml_prediction_agent(
                df=df.copy(deep=True),
                dataset_id=dataset_id,
                target_column=request.target_column,
                task_type=task_type,
                model_name=best_name,
                feature_columns=request.feature_columns,
                confirm_task=True,
                test_size=request.test_size,
                run_explainability=True,
            )
            ml_result["model_comparison"] = comp["comparison"]
            ml_result["best_model_name"] = best_name
            ml_result["failed_models"] = comp.get("failed_models", [])
        else:
            ml_result = run_ml_prediction_agent(
                df=df.copy(deep=True),
                dataset_id=dataset_id,
                target_column=request.target_column,
                task_type=task_type,
                model_name=request.model_name,
                feature_columns=request.feature_columns,
                confirm_task=True,
                test_size=request.test_size,
                run_explainability=True,
            )

        safe_result = save_analysis_history(
            db=db,
            dataset_id=dataset_id,
            analysis_type="ml_prediction",
            result=ml_result,
            user_id=current_user.id,
        )

        log_user_activity(
            db, current_user,
            action="ml_train",
            analysis_type=task_type,
            agents_used=["ml_prediction_agent", ml_result.get("model_name", "ml_model")],
            llm_mode="ml_pipeline",
            execution_time_seconds=round(time.perf_counter() - t0, 2),
            meta={"compare_all": request.compare_all, "task_type": task_type},
        )
        return {"message": "Model training completed.", "dataset_id": dataset_id, "result": safe_result}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"ML training failed: {str(error)}")


@router.post("/datasets/{dataset_id}/ml/predict")
def predict_ml_record_endpoint(
    dataset_id: str,
    request: MLPredictRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Run real-time single-record prediction using a saved `.joblib` model."""
    get_dataset_record(dataset_id, db, current_user)
    try:
        prediction = predict_single_record(
            dataset_id=dataset_id,
            model_name=request.model_name,
            input_data=request.input_data,
        )
        log_user_activity(
            db, current_user,
            action="ml_predict",
            analysis_type="inference",
            agents_used=[request.model_name],
            llm_mode="ml_pipeline",
        )
        return make_json_safe(prediction)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=400, detail=f"Prediction failed: {str(error)}")


@router.post("/datasets/{dataset_id}/ml/forecast")
def forecast_ml_endpoint(
    dataset_id: str,
    request: MLForecastRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Forecast future metric values and persist to history."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    try:
        forecast_res = forecast_metric(
            df=df.copy(deep=True),
            date_column=request.date_column,
            metric_column=request.metric_column,
            periods=request.periods,
            frequency=request.frequency,
        )
        safe_result = save_analysis_history(
            db=db,
            dataset_id=dataset_id,
            analysis_type="ml_forecast",
            result=forecast_res,
            user_id=current_user.id,
        )
        log_user_activity(
            db, current_user,
            action="ml_forecast",
            analysis_type="forecasting",
            agents_used=["time_series_forecaster"],
            llm_mode="ml_pipeline",
        )
        return {"message": "Forecasting completed.", "dataset_id": dataset_id, "result": safe_result}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Forecasting failed: {str(error)}")


@router.post("/datasets/{dataset_id}/ml/segment")
def segment_ml_endpoint(
    dataset_id: str,
    request: MLSegmentRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Segment records via K-Means clustering and save to history."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    try:
        seg_res = segment_records(
            df=df.copy(deep=True),
            feature_columns=request.feature_columns,
            n_clusters=request.n_clusters,
        )
        safe_result = save_analysis_history(
            db=db,
            dataset_id=dataset_id,
            analysis_type="ml_segmentation",
            result=seg_res,
            user_id=current_user.id,
        )
        log_user_activity(
            db, current_user,
            action="ml_segmentation",
            analysis_type="clustering",
            agents_used=["kmeans_segmentation"],
            llm_mode="ml_pipeline",
        )
        return {"message": "Segmentation completed.", "dataset_id": dataset_id, "result": safe_result}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Segmentation failed: {str(error)}")


@router.post("/datasets/{dataset_id}/ml/anomalies")
def anomalies_ml_endpoint(
    dataset_id: str,
    request: MLAnomalyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Detect unusual records via Isolation Forest and persist top anomalies."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    try:
        report, results_df = detect_anomalies(
            df=df.copy(deep=True),
            feature_columns=request.feature_columns,
            contamination=request.contamination,
        )
        flagged = results_df[results_df["is_anomaly"]].head(15)
        anom_res = {**report, "top_anomalies": flagged.to_dict(orient="records")}
        safe_result = save_analysis_history(
            db=db,
            dataset_id=dataset_id,
            analysis_type="anomaly_detection",
            result=anom_res,
            user_id=current_user.id,
        )
        log_user_activity(
            db, current_user,
            action="anomaly_detection",
            analysis_type="anomaly_detection",
            agents_used=["isolation_forest"],
            llm_mode="ml_pipeline",
        )
        return {"message": "Anomaly detection completed.", "dataset_id": dataset_id, "result": safe_result}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Anomaly detection failed: {str(error)}")


# =====================================================
# REPORT EXPORTS (CSV, EXCEL, PDF)
# =====================================================

def _get_latest_history_result(db: Session, dataset_id: str, analysis_type: str):
    row = (
        db.query(AnalysisHistory)
        .filter(
            AnalysisHistory.dataset_id == dataset_id,
            AnalysisHistory.analysis_type == analysis_type,
        )
        .order_by(AnalysisHistory.created_at.desc())
        .first()
    )
    return row.result if row and isinstance(row.result, dict) else None


@router.get("/datasets/{dataset_id}/export/csv")
def export_dataset_csv(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export active (cleaned if available) dataset as downloadable CSV."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    csv_bytes = generate_csv_bytes(df)
    stem = Path(dataset.filename).stem
    log_user_activity(db, current_user, action="report_export", analysis_type="csv_export", llm_mode="none")
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{stem}_export.csv"'},
    )


@router.get("/datasets/{dataset_id}/export/excel")
def export_dataset_excel(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export multi-sheet Excel business report."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    profile_rep = _get_latest_history_result(db, dataset_id, "profile") or profile_dataset(df)
    kpi_rep = _get_latest_history_result(db, dataset_id, "kpis")
    latest_ai = _get_latest_history_result(db, dataset_id, "ai_analysis")

    excel_bytes = generate_excel_bytes(
        dataset_name=dataset.filename,
        df=df,
        profile_report=profile_rep,
        kpi_report=kpi_rep,
        latest_ai=latest_ai,
    )
    stem = Path(dataset.filename).stem
    log_user_activity(db, current_user, action="report_export", analysis_type="excel_export", llm_mode="none")
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{stem}_report.xlsx"'},
    )


@router.get("/datasets/{dataset_id}/export/pdf")
def export_dataset_pdf(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Export multi-page executive PDF business report."""
    dataset = get_dataset_record(dataset_id, db, current_user)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    profile_rep = _get_latest_history_result(db, dataset_id, "profile") or profile_dataset(df)
    kpi_rep = _get_latest_history_result(db, dataset_id, "kpis")
    latest_ai = _get_latest_history_result(db, dataset_id, "ai_analysis")
    latest_eda = _get_latest_history_result(db, dataset_id, "eda")
    chart_paths = (latest_eda or {}).get("generated_charts") or []

    pdf_bytes = generate_pdf_bytes(
        dataset_name=dataset.filename,
        df=df,
        profile_report=profile_rep,
        kpi_report=kpi_rep,
        latest_ai=latest_ai,
        chart_paths=chart_paths,
    )
    stem = Path(dataset.filename).stem
    log_user_activity(db, current_user, action="report_export", analysis_type="pdf_export", llm_mode="none")
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{stem}_executive_report.pdf"'},
    )
