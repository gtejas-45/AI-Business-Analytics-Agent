
from pathlib import Path
from io import BytesIO
from uuid import uuid4

import pandas as pd
import numpy as np

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Depends
)

from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.models import Dataset, AnalysisHistory

from backend.data_engine.profiling import profile_dataset
from backend.data_engine.cleaning import clean_dataset
from backend.data_engine.eda import run_eda
from backend.data_engine.kpi_engine import run_kpi_engine

from backend.database.sql_engine import execute_read_only_query


router = APIRouter(
    prefix="/api",
    tags=["Business Analytics"]
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

UPLOAD_DIR = PROJECT_ROOT / "datasets" / "uploads"

UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_FILE_SIZE = 20 * 1024 * 1024


class KPIRequest(BaseModel):
    semantic_mapping: dict[str, str] = Field(
        default_factory=dict
    )


class SQLRequest(BaseModel):
    query: str


def make_json_safe(value):

    if isinstance(value, pd.DataFrame):
        return value.to_dict(orient="records")

    if isinstance(value, pd.Series):
        return value.to_dict()

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    if isinstance(value, np.ndarray):
        return value.tolist()

    if isinstance(value, dict):
        return {
            str(key): make_json_safe(item)
            for key, item in value.items()
        }

    if isinstance(value, (list, tuple)):
        return [
            make_json_safe(item)
            for item in value
        ]

    if isinstance(value, np.generic):
        return make_json_safe(value.item())

    if value is None or value is pd.NA or value is pd.NaT:
        return None

    if isinstance(value, float) and not np.isfinite(value):
        return None

    return value


def read_uploaded_dataset(filename, content):

    extension = Path(filename).suffix.lower()

    if extension == ".csv":

        for encoding in [
            "utf-8",
            "utf-8-sig",
            "cp1252",
            "latin1"
        ]:

            try:

                return pd.read_csv(
                    BytesIO(content),
                    encoding=encoding
                )

            except UnicodeDecodeError:
                continue

        raise ValueError("Unable to decode CSV file.")

    elif extension in [".xlsx", ".xls"]:

        return pd.read_excel(
            BytesIO(content)
        )

    else:

        raise ValueError(
            "Only CSV, XLSX and XLS files are supported."
        )


def get_dataset_record(dataset_id, db):

    dataset = db.query(Dataset).filter(
        Dataset.id == dataset_id
    ).first()

    if dataset is None:

        raise HTTPException(
            status_code=404,
            detail="Dataset not found."
        )

    return dataset



def load_dataset_from_record(dataset, use_cleaned=False):

    if use_cleaned and dataset.cleaned_file_path:

        file_path = Path(dataset.cleaned_file_path)

    else:

        file_path = Path(dataset.file_path)

    if not file_path.exists():

        raise HTTPException(
            status_code=404,
            detail="Dataset file not found on disk."
        )

    if file_path.suffix.lower() == ".csv":

        encodings = [
            "utf-8",
            "utf-8-sig",
            "cp1252",
            "latin1"
        ]

        for encoding in encodings:

            try:

                df = pd.read_csv(
                    file_path,
                    encoding=encoding
                )

                print(
                    f"Dataset loaded successfully using {encoding}"
                )

                return df

            except UnicodeDecodeError:

                continue

        raise HTTPException(
            status_code=400,
            detail="Unable to decode CSV file."

        )

    elif file_path.suffix.lower() in [".xlsx", ".xls"]:

        return pd.read_excel(file_path)

    raise HTTPException(
        status_code=400,
        detail="Unsupported stored file format."
    )


def save_analysis_history(
    db,
    dataset_id,
    analysis_type,
    result
):

    safe_result = make_json_safe(result)

    history = AnalysisHistory(
        dataset_id=dataset_id,
        analysis_type=analysis_type,
        result=safe_result
    )

    db.add(history)

    db.commit()

    return safe_result


@router.post("/upload")
async def upload_dataset(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

    if not file.filename:

        raise HTTPException(
            status_code=400,
            detail="Filename is missing."
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:

        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="File size exceeds 20 MB."
        )

    try:

        filename = Path(file.filename).name

        df = read_uploaded_dataset(
            filename,
            content
        )

        if df.empty:

            raise ValueError("Dataset is empty.")

        if len(df.columns) == 0:

            raise ValueError("Dataset has no columns.")

        if not df.columns.is_unique:

            raise ValueError("Duplicate column names found.")

        dataset_id = str(uuid4())

        extension = Path(filename).suffix.lower()

        stored_path = UPLOAD_DIR / (
            dataset_id + extension
        )

        stored_path.write_bytes(content)

        dataset = Dataset(
            id=dataset_id,
            filename=filename,
            file_path=str(stored_path),
            row_count=len(df),
            column_count=len(df.columns)
        )

        db.add(dataset)

        db.commit()

        db.refresh(dataset)

        return {
            "message": "Dataset uploaded and saved successfully.",
            "dataset_id": dataset.id,
            "filename": dataset.filename,
            "rows": dataset.row_count,
            "columns": dataset.column_count,
            "column_names": df.columns.tolist()
        }

    except HTTPException:
        raise

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=f"Upload failed: {str(error)}"
        )


@router.get("/datasets")
def list_datasets(
    db: Session = Depends(get_db)
):

    datasets = db.query(Dataset).order_by(
        Dataset.created_at.desc()
    ).all()

    return {
        "datasets": [
            {
                "dataset_id": item.id,
                "filename": item.filename,
                "rows": item.row_count,
                "columns": item.column_count,
                "created_at": item.created_at.isoformat()
            }
            for item in datasets
        ]
    }


@router.get("/datasets/{dataset_id}/profile")
def get_profile(
    dataset_id: str,
    db: Session = Depends(get_db)
):

    dataset = get_dataset_record(dataset_id, db)

    df = load_dataset_from_record(dataset)

    try:

        report = profile_dataset(df)

        safe_report = save_analysis_history(
            db,
            dataset_id,
            "profile",
            report
        )

        return {
            "dataset_id": dataset_id,
            "profile_report": safe_report
        }

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Profiling failed: {str(error)}"
        )


@router.post("/datasets/{dataset_id}/clean")
def clean_uploaded_dataset(
    dataset_id: str,
    db: Session = Depends(get_db)
):

    dataset = get_dataset_record(dataset_id, db)

    df = load_dataset_from_record(dataset)

    try:

        cleaned_df, cleaning_report = clean_dataset(
            df.copy(deep=True)
        )

        cleaned_path = UPLOAD_DIR / (
            dataset_id + "_cleaned.csv"
        )

        cleaned_df.to_csv(
            cleaned_path,
            index=False,
            encoding="utf-8-sig"
        )

        dataset.cleaned_file_path = str(cleaned_path)

        db.commit()

        result = {
            "cleaning_report": cleaning_report,
            "remaining_missing_values": cleaned_df.isnull().sum(),
            "cleaned_rows": len(cleaned_df),
            "cleaned_columns": len(cleaned_df.columns)
        }

        safe_result = save_analysis_history(
            db,
            dataset_id,
            "cleaning",
            result
        )

        return {
            "message": "Dataset cleaned and saved successfully.",
            "dataset_id": dataset_id,
            "result": safe_result
        }

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"Cleaning failed: {str(error)}"
        )


@router.get("/datasets/{dataset_id}/eda")
def get_eda(
    dataset_id: str,
    db: Session = Depends(get_db)
):

    dataset = get_dataset_record(dataset_id, db)

    df = load_dataset_from_record(
        dataset,
        use_cleaned=True
    )

    try:

        output_dir = (
            PROJECT_ROOT
            / "reports"
            / "eda"
            / dataset_id
        )

        report = run_eda(
            df.copy(deep=True),
            output_dir=output_dir
        )

        safe_report = save_analysis_history(
            db,
            dataset_id,
            "eda",
            report
        )

        return {
            "message": "EDA completed successfully.",
            "dataset_id": dataset_id,
            "eda_report": safe_report
        }

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail=f"EDA failed: {str(error)}"
        )


@router.post("/datasets/{dataset_id}/kpis")
def get_kpis(
    dataset_id: str,
    request: KPIRequest,
    db: Session = Depends(get_db)
):

    dataset = get_dataset_record(dataset_id, db)

    df = load_dataset_from_record(
        dataset,
        use_cleaned=True
    )

    try:

        report = run_kpi_engine(
            df.copy(deep=True),
            semantic_mapping=request.semantic_mapping
        )

        safe_report = save_analysis_history(
            db,
            dataset_id,
            "kpis",
            report
        )

        return {
            "message": "KPI calculation completed.",
            "dataset_id": dataset_id,
            "kpi_report": safe_report
        }

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=f"KPI calculation failed: {str(error)}"
        )


@router.get("/datasets/{dataset_id}/history")
def get_analysis_history(
    dataset_id: str,
    db: Session = Depends(get_db)
):

    get_dataset_record(dataset_id, db)

    history = db.query(AnalysisHistory).filter(
        AnalysisHistory.dataset_id == dataset_id
    ).order_by(
        AnalysisHistory.created_at.desc()
    ).all()

    return {
        "dataset_id": dataset_id,
        "history": [
            {
                "id": item.id,
                "analysis_type": item.analysis_type,
                "result": item.result,
                "created_at": item.created_at.isoformat()
            }
            for item in history
        ]
    }


@router.post("/sql/query")
def run_sql_query(
    request: SQLRequest,
    db: Session = Depends(get_db)
):

    try:

        result = execute_read_only_query(
            request.query,
            db
        )

        return {
            "message": "Read-only query executed successfully.",
            "rows": result
        }

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        db.rollback()

        raise HTTPException(
            status_code=400,
            detail=f"SQL query failed: {str(error)}"
        )
