
from pathlib import Path
from io import BytesIO
from uuid import uuid4

import pandas as pd
import numpy as np

from fastapi.responses import FileResponse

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
from backend.agents.workflow import run_business_workflow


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

class AIAnalysisRequest(BaseModel):

    question: str = Field(
        min_length=3,
        max_length=2000
    )

    enable_llm_agents: bool = False

    semantic_mapping: dict[str, str] = Field(
        default_factory=dict
    )

    target_column: str | None = None

    task_type: str | None = None

    feature_columns: list[str] | None = None

    confirm_task: bool = False

    metric_column: str | None = None

    group_columns: list[str] | None = None

    date_column: str | None = None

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

@router.get("/datasets/{dataset_id}/eda/charts/{filename}")
def get_eda_chart(
    dataset_id: str,
    filename: str,
    db: Session = Depends(get_db)
):

    # Verify that the dataset exists.
    get_dataset_record(dataset_id, db)

    # Only allow a simple PNG filename.
    if Path(filename).name != filename or not filename.lower().endswith(".png"):
        raise HTTPException(
            status_code=400,
            detail="Invalid chart filename."
        )

    # Locate the chart inside this dataset's EDA folder.
    output_dir = (
        PROJECT_ROOT
        / "reports"
        / "eda"
        / dataset_id
    ).resolve()

    chart_path = (output_dir / filename).resolve()

    # Prevent access outside the dataset's chart directory.
    if chart_path.parent != output_dir:
        raise HTTPException(
            status_code=400,
            detail="Invalid chart path."
        )

    if not chart_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="EDA chart not found. Run EDA first."
        )

    return FileResponse(
        path=str(chart_path),
        media_type="image/png",
        filename=filename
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


# =====================================================
# AI BUSINESS ANALYST ENDPOINT
# =====================================================

@router.post("/datasets/{dataset_id}/analyze")
def analyze_dataset_with_ai(
    dataset_id: str,
    request: AIAnalysisRequest,
    db: Session = Depends(get_db)
):

    # -----------------------------------------------
    # STEP 1: VALIDATE QUESTION
    # -----------------------------------------------

    question = request.question.strip()

    if not question:

        raise HTTPException(
            status_code=400,
            detail="Please enter a business question."
        )

    # -----------------------------------------------
    # STEP 2: GET DATASET FROM DATABASE
    # -----------------------------------------------

    dataset = get_dataset_record(
        dataset_id,
        db
    )

    # Prefer the cleaned dataset when available.
    df = load_dataset_from_record(
        dataset,
        use_cleaned=True
    )

    if df.empty:

        raise HTTPException(
            status_code=400,
            detail="The selected dataset is empty."
        )

    # -----------------------------------------------
    # STEP 3: VALIDATE OPTIONAL COLUMN INPUTS
    # -----------------------------------------------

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

    invalid_columns = [
        column
        for column in requested_columns
        if column not in df.columns
    ]

    if invalid_columns:

        raise HTTPException(
            status_code=400,
            detail={
                "message": "One or more selected columns do not exist.",
                "invalid_columns": invalid_columns,
                "available_columns": df.columns.tolist()
            }
        )

    # -----------------------------------------------
    # STEP 4: RUN EXISTING LANGGRAPH WORKFLOW
    # -----------------------------------------------

    try:

        print("\n========== AI ANALYST API ==========")

        print("Dataset:", dataset.filename)

        print("Question:", question)

        print("LLM enabled:", request.enable_llm_agents)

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

            database_enabled=False

        )

        # -------------------------------------------
        # STEP 5: PREPARE JSON-SAFE RESPONSE
        # -------------------------------------------

        safe_result = make_json_safe(result)

        # -------------------------------------------
        # STEP 6: SAVE ANALYSIS HISTORY
        # -------------------------------------------

        save_analysis_history(
            db=db,
            dataset_id=dataset_id,
            analysis_type="ai_analysis",
            result=safe_result
        )

        # -------------------------------------------
        # STEP 7: RETURN COMPLETE RESULT
        # -------------------------------------------

        return {

            "message": "AI analysis workflow completed.",

            "dataset_id": dataset_id,

            "dataset_name": dataset.filename,

            "dataset_overview": {
                "rows": int(df.shape[0]),
                "columns": int(df.shape[1]),
                "column_names": df.columns.tolist()
            },

            "question": question,

            "status": safe_result.get(
                "status",
                "unknown"
            ),

            "answer": safe_result.get(
                "final_answer",
                "No final answer was generated."
            ),

            "selected_agents": safe_result.get(
                "selected_agents",
                []
            ),

            "executed_agents": safe_result.get(
                "executed_agents",
                []
            ),

            "skipped_agents": safe_result.get(
                "skipped_agents",
                []
            ),

            "errors": safe_result.get(
                "errors",
                []
            ),

            "agent_results": {

                "data_analyst": safe_result.get(
                    "data_analyst_result"
                ),

                "tool_calling": safe_result.get(
                    "tool_calling_result"
                ),

                "sql": safe_result.get(
                    "sql_result"
                ),

                "ml_prediction": safe_result.get(
                    "ml_prediction_result"
                ),

                "root_cause": safe_result.get(
                    "root_cause_result"
                ),

                "visualization": safe_result.get(
                    "visualization_result"
                ),

                "decision_support": safe_result.get(
                    "decision_support_result"
                )

            }

        }

    except HTTPException:

        raise

    except Exception as error:

        db.rollback()

        print("AI Analyst API failed:", error)

        raise HTTPException(
            status_code=500,
            detail=f"AI analysis failed: {str(error)}"
        )
