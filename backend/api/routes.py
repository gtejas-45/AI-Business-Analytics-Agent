
from pathlib import Path
from io import BytesIO
from uuid import uuid4
import time

import joblib
import pandas as pd
import numpy as np

from fastapi.responses import FileResponse, Response

from fastapi import (
    APIRouter,
    UploadFile,
    File,
    HTTPException,
    Depends,
    Query
)

from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.database.connection import get_db
from backend.database.models import Dataset, AnalysisHistory

from backend.data_engine.profiling import profile_dataset
from backend.data_engine.cleaning import clean_dataset
from backend.data_engine.eda import run_eda, detect_column_types
from backend.data_engine.kpi_engine import run_kpi_engine
from backend.data_engine.report_generator import (
    generate_csv_bytes,
    generate_excel_bytes,
    generate_pdf_bytes
)

from backend.database.sql_engine import execute_read_only_query
from backend.agents.workflow import run_business_workflow
from backend.agents.ml_prediction_agent import run_ml_prediction_agent
from backend.ml_engine.task_detector import suggest_task_type
from backend.ml_engine.explainability import explain_model
from backend.ml_engine.anomaly_detection import detect_anomalies
from backend.ml_engine.advanced_ml import (
    compare_prediction_models,
    predict_single_record,
    forecast_metric,
    segment_records
)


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

    conversation_history: list[dict] = Field(
        default_factory=list
    )


class MLSuggestRequest(BaseModel):
    target_column: str


class MLTrainRequest(BaseModel):
    target_column: str
    task_type: str | None = None
    model_name: str | None = None
    feature_columns: list[str] | None = None
    test_size: float = 0.2
    compare_all: bool = False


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

            conversation_history=request.conversation_history

        )

        execution_time = round(time.perf_counter() - start_time, 2)

        # -------------------------------------------
        # STEP 5: PREPARE JSON-SAFE RESPONSE
        # -------------------------------------------

        safe_result = make_json_safe(result)
        safe_result["execution_time_seconds"] = execution_time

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

            "execution_time_seconds": execution_time,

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


# Health check endpoint used by the React Topbar and deployment health monitors
@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    try:
        # Run a lightweight query to confirm PostgreSQL is reachable
        db.execute(text("SELECT 1"))
        return {
            "status": "ok",
            "database": "connected",
            "version": "1.0.0",
        }
    except Exception as error:
        raise HTTPException(
            status_code=503,
            detail=f"Database unavailable: {str(error)}",
        )


# Dashboard stats endpoint connecting PostgreSQL Dataset and AnalysisHistory tables to Dashboard.jsx
@router.get("/dashboard/stats")
def get_dashboard_stats(db: Session = Depends(get_db)):
    # Count stored datasets and completed analysis runs
    total_datasets = db.query(Dataset).count()
    total_analyses = db.query(AnalysisHistory).count()
    ai_insights_count = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.analysis_type == "ai_analysis")
        .count()
    )
    ml_predictions_count = (
        db.query(AnalysisHistory)
        .filter(
            AnalysisHistory.analysis_type.in_(
                ["ml_prediction", "ml_forecast", "ml_segmentation", "anomaly_detection"]
            )
        )
        .count()
    )

    # Fetch the 8 most recent analyses joined with their dataset filenames
    recent_rows = (
        db.query(AnalysisHistory, Dataset.filename)
        .join(Dataset, AnalysisHistory.dataset_id == Dataset.id)
        .order_by(AnalysisHistory.created_at.desc())
        .limit(8)
        .all()
    )

    # Format a short readable summary for the Dashboard Recent Activity card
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
        "analyses_completed": total_analyses,
        "ai_insights": ai_insights_count,
        "ml_predictions": ml_predictions_count,
        "recent_activity": recent_activity,
    }


# Global history endpoint consumed by AnalysisHistory.jsx with optional dataset and type filters
@router.get("/history")
def list_all_history(
    dataset_id: str | None = Query(default=None),
    analysis_type: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    # Join AnalysisHistory with Dataset so each card displays the dataset name
    query = (
        db.query(AnalysisHistory, Dataset.filename)
        .join(Dataset, AnalysisHistory.dataset_id == Dataset.id)
    )

    if dataset_id:
        query = query.filter(AnalysisHistory.dataset_id == dataset_id)
    if analysis_type:
        query = query.filter(AnalysisHistory.analysis_type == analysis_type)

    rows = (
        query.order_by(AnalysisHistory.created_at.desc())
        .limit(limit)
        .all()
    )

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


# Delete a single history record from PostgreSQL when requested from AnalysisHistory.jsx
@router.delete("/history/{history_id}")
def delete_history_item(history_id: int, db: Session = Depends(get_db)):
    record = (
        db.query(AnalysisHistory)
        .filter(AnalysisHistory.id == history_id)
        .first()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="History record not found.")
    db.delete(record)
    db.commit()
    return {"message": "History record deleted.", "id": history_id}


# Return column names, detected types, and sample values for AIAnalyst, Visualizations, and MLPredictions dropdowns
@router.get("/datasets/{dataset_id}/columns")
def get_dataset_columns(dataset_id: str, db: Session = Depends(get_db)):
    # Load dataset file and detect numerical, categorical, and datetime columns via eda.py
    dataset = get_dataset_record(dataset_id, db)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    detected = detect_column_types(df)

    # Collect up to 5 sample values per column so live ML prediction forms can pre-fill defaults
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


# Aggregate dataset columns into JSON points for InteractiveChart.jsx on the Visualizations page
@router.post("/datasets/{dataset_id}/chart-data")
def get_interactive_chart_data(
    dataset_id: str,
    request: ChartDataRequest,
    db: Session = Depends(get_db),
):
    # Read cleaned dataset if available and validate selected X/Y columns
    dataset = get_dataset_record(dataset_id, db)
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

    # Bar or Line grouped aggregation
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


# Suggest regression or classification using task_detector.py for MLPredictions.jsx
@router.post("/datasets/{dataset_id}/ml/suggest-task")
def suggest_ml_task(
    dataset_id: str,
    request: MLSuggestRequest,
    db: Session = Depends(get_db),
):
    dataset = get_dataset_record(dataset_id, db)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    try:
        return make_json_safe(suggest_task_type(df, request.target_column))
    except Exception as error:
        raise HTTPException(status_code=400, detail=str(error))


# Train a single ML model or compare all 3 algorithms and save results to PostgreSQL history
@router.post("/datasets/{dataset_id}/ml/train")
def train_ml_model_endpoint(
    dataset_id: str,
    request: MLTrainRequest,
    db: Session = Depends(get_db),
):
    # Load dataset record from DB and read cleaned CSV if available
    dataset = get_dataset_record(dataset_id, db)
    df = load_dataset_from_record(dataset, use_cleaned=True)

    try:
        # Detect default task type if user did not override it
        task_suggestion = suggest_task_type(df, request.target_column)
        task_type = request.task_type or task_suggestion["suggested_task_type"]

        if request.compare_all:
            # Compare all algorithms via advanced_ml.py then explain the best model
            comp = compare_prediction_models(
                df=df.copy(deep=True),
                dataset_id=dataset_id,
                target_column=request.target_column,
                task_type=task_type,
                feature_columns=request.feature_columns,
                test_size=request.test_size,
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
        else:
            # Train only the user-selected algorithm via ml_prediction_agent.py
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

        # Save ML metrics and feature importance in PostgreSQL analysis_history
        safe_result = save_analysis_history(
            db=db,
            dataset_id=dataset_id,
            analysis_type="ml_prediction",
            result=ml_result,
        )
        return {"message": "Model training completed.", "dataset_id": dataset_id, "result": safe_result}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"ML training failed: {str(error)}")


# Predict one new record in real time using the saved .joblib pipeline
@router.post("/datasets/{dataset_id}/ml/predict")
def predict_ml_record_endpoint(
    dataset_id: str,
    request: MLPredictRequest,
    db: Session = Depends(get_db),
):
    get_dataset_record(dataset_id, db)
    try:
        prediction = predict_single_record(
            dataset_id=dataset_id,
            model_name=request.model_name,
            input_data=request.input_data,
        )
        return make_json_safe(prediction)
    except FileNotFoundError as error:
        raise HTTPException(status_code=404, detail=str(error))
    except Exception as error:
        raise HTTPException(status_code=400, detail=f"Prediction failed: {str(error)}")


# Forecast future metric values using advanced_ml.forecast_metric and save to history
@router.post("/datasets/{dataset_id}/ml/forecast")
def forecast_ml_endpoint(
    dataset_id: str,
    request: MLForecastRequest,
    db: Session = Depends(get_db),
):
    dataset = get_dataset_record(dataset_id, db)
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
        )
        return {"message": "Forecasting completed.", "dataset_id": dataset_id, "result": safe_result}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Forecasting failed: {str(error)}")


# Segment dataset records using K-Means clustering and save summary to history
@router.post("/datasets/{dataset_id}/ml/segment")
def segment_ml_endpoint(
    dataset_id: str,
    request: MLSegmentRequest,
    db: Session = Depends(get_db),
):
    dataset = get_dataset_record(dataset_id, db)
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
        )
        return {"message": "Segmentation completed.", "dataset_id": dataset_id, "result": safe_result}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Segmentation failed: {str(error)}")


# Detect unusual rows using Isolation Forest from anomaly_detection.py and save top anomalies
@router.post("/datasets/{dataset_id}/ml/anomalies")
def anomalies_ml_endpoint(
    dataset_id: str,
    request: MLAnomalyRequest,
    db: Session = Depends(get_db),
):
    dataset = get_dataset_record(dataset_id, db)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    try:
        report, results_df = detect_anomalies(
            df=df.copy(deep=True),
            feature_columns=request.feature_columns,
            contamination=request.contamination,
        )
        flagged = results_df[results_df["is_anomaly"]].head(15)
        anom_res = {
            **report,
            "top_anomalies": flagged.to_dict(orient="records"),
        }
        safe_result = save_analysis_history(
            db=db,
            dataset_id=dataset_id,
            analysis_type="anomaly_detection",
            result=anom_res,
        )
        return {"message": "Anomaly detection completed.", "dataset_id": dataset_id, "result": safe_result}
    except Exception as error:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Anomaly detection failed: {str(error)}")


# Helper to fetch the newest stored report of a given type from PostgreSQL for exports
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


# Export active dataset as downloadable CSV via report_generator.py
@router.get("/datasets/{dataset_id}/export/csv")
def export_dataset_csv(dataset_id: str, db: Session = Depends(get_db)):
    dataset = get_dataset_record(dataset_id, db)
    df = load_dataset_from_record(dataset, use_cleaned=True)
    csv_bytes = generate_csv_bytes(df)
    stem = Path(dataset.filename).stem
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{stem}_export.csv"'},
    )


# Export multi-sheet Excel business report combining dataset, profile, KPIs, and AI insights
@router.get("/datasets/{dataset_id}/export/excel")
def export_dataset_excel(dataset_id: str, db: Session = Depends(get_db)):
    dataset = get_dataset_record(dataset_id, db)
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
    return Response(
        content=excel_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{stem}_report.xlsx"'},
    )


# Export executive multi-page PDF report with overview, KPIs, AI insights, and EDA charts
@router.get("/datasets/{dataset_id}/export/pdf")
def export_dataset_pdf(dataset_id: str, db: Session = Depends(get_db)):
    dataset = get_dataset_record(dataset_id, db)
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
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{stem}_executive_report.pdf"'},
    )
