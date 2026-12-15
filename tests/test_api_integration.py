# End-to-end FastAPI, ML, and report export integration tests
# Uses an isolated in-memory SQLite DB override so PostgreSQL data stays untouched

import io
import shutil
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from backend.api.routes import PROJECT_ROOT, UPLOAD_DIR
from backend.database.connection import Base, get_db
from backend.database.sql_engine import validate_sql_query
from backend.main import app
from backend.ml_engine.trainer import MODEL_DIR


# Isolated in-memory SQLite database for safe integration tests
TEST_ENGINE = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(
    bind=TEST_ENGINE,
    autoflush=False,
    autocommit=False,
)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=TEST_ENGINE)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=TEST_ENGINE)


@pytest.fixture(scope="module")
def sample_dataset_id(client):
    """Upload a realistic business dataset once for integration tests and clean up afterward."""
    rows = []
    categories = ["Technology", "Furniture", "Office Supplies"]
    regions = ["North", "South", "East", "West"]
    dates = pd.date_range("2025-01-01", periods=36, freq="MS")

    for i, dt in enumerate(dates):
        cat = categories[i % 3]
        reg = regions[i % 4]
        sales = 1000 + (i * 55) + (200 if cat == "Technology" else 0)
        profit = round(sales * (0.22 if cat == "Technology" else 0.12), 2)
        rows.append(
            {
                "OrderDate": dt.strftime("%Y-%m-%d"),
                "Category": cat,
                "Region": reg,
                "Sales": sales,
                "Profit": profit,
                "Quantity": 2 + (i % 7),
            }
        )

    csv_buffer = io.StringIO()
    pd.DataFrame(rows).to_csv(csv_buffer, index=False)

    res = client.post(
        "/api/upload",
        files={"file": ("test_sales.csv", csv_buffer.getvalue().encode("utf-8"), "text/csv")},
    )
    assert res.status_code == 200
    dataset_id = res.json()["dataset_id"]

    yield dataset_id

    # Clean up temporary files created on disk for this test dataset
    for suffix in [".csv", "_cleaned.csv"]:
        p = UPLOAD_DIR / f"{dataset_id}{suffix}"
        if p.exists():
            p.unlink()
    eda_dir = PROJECT_ROOT / "reports" / "eda" / dataset_id
    if eda_dir.exists():
        shutil.rmtree(eda_dir, ignore_errors=True)
    model_dir = MODEL_DIR / dataset_id
    if model_dir.exists():
        shutil.rmtree(model_dir, ignore_errors=True)


def test_health_and_home(client):
    home_res = client.get("/")
    assert home_res.status_code == 200
    assert home_res.json()["status"] == "active"

    health_res = client.get("/api/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "ok"


def test_upload_validation_edge_cases(client):
    empty_res = client.post(
        "/api/upload",
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert empty_res.status_code == 400

    bad_ext = client.post(
        "/api/upload",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad_ext.status_code == 400


def test_dataset_profile_clean_eda_kpis_and_columns(client, sample_dataset_id):
    list_res = client.get("/api/datasets")
    assert list_res.status_code == 200
    assert any(d["dataset_id"] == sample_dataset_id for d in list_res.json()["datasets"])

    cols_res = client.get(f"/api/datasets/{sample_dataset_id}/columns")
    assert cols_res.status_code == 200
    assert "Sales" in cols_res.json()["detected_columns"]["numerical"]

    prof_res = client.get(f"/api/datasets/{sample_dataset_id}/profile")
    assert prof_res.status_code == 200
    assert prof_res.json()["profile_report"]["dataset_overview"]["total_rows"] == 36

    clean_res = client.post(f"/api/datasets/{sample_dataset_id}/clean")
    assert clean_res.status_code == 200

    eda_res = client.get(f"/api/datasets/{sample_dataset_id}/eda")
    assert eda_res.status_code == 200
    charts = eda_res.json()["eda_report"]["generated_charts"]
    assert len(charts) > 0

    first_chart = Path(charts[0]).name
    chart_img = client.get(f"/api/datasets/{sample_dataset_id}/eda/charts/{first_chart}")
    assert chart_img.status_code == 200

    kpi_res = client.post(f"/api/datasets/{sample_dataset_id}/kpis", json={"semantic_mapping": {}})
    assert kpi_res.status_code == 200
    assert "business_kpis" in kpi_res.json()["kpi_report"]


def test_interactive_chart_data(client, sample_dataset_id):
    bar_res = client.post(
        f"/api/datasets/{sample_dataset_id}/chart-data",
        json={"chart_type": "bar", "x_column": "Category", "y_column": "Sales", "aggregation": "sum"},
    )
    assert bar_res.status_code == 200
    assert len(bar_res.json()["points"]) == 3

    scatter_res = client.post(
        f"/api/datasets/{sample_dataset_id}/chart-data",
        json={"chart_type": "scatter", "x_column": "Sales", "y_column": "Profit"},
    )
    assert scatter_res.status_code == 200
    assert len(scatter_res.json()["points"]) == 36


def test_ai_analyst_workflow_and_followup(client, sample_dataset_id):
    res = client.post(
        f"/api/datasets/{sample_dataset_id}/analyze",
        json={
            "question": "Analyze sales and profit by category. Why did profit change and recommend actions?",
            "enable_llm_agents": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] in ("success", "partial")
    assert "data_analyst" in body["executed_agents"]
    assert "root_cause" in body["executed_agents"]
    assert body["agent_results"]["decision_support"]["recommendations"]

    # Follow-up question with conversation context
    followup_res = client.post(
        f"/api/datasets/{sample_dataset_id}/analyze",
        json={
            "question": "Based on that, what recommendations should we prioritize?",
            "enable_llm_agents": False,
            "conversation_history": [{"question": body["question"], "answer": body["answer"]}],
        },
    )
    assert followup_res.status_code == 200

    # Invalid column should return 400
    bad_col_res = client.post(
        f"/api/datasets/{sample_dataset_id}/analyze",
        json={"question": "Analyze data", "metric_column": "NonExistentCol"},
    )
    assert bad_col_res.status_code == 400


def test_ml_train_compare_predict_forecast_segment_anomalies(client, sample_dataset_id):
    suggest = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/suggest-task",
        json={"target_column": "Profit"},
    )
    assert suggest.status_code == 200
    assert suggest.json()["suggested_task_type"] == "regression"

    train = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/train",
        json={"target_column": "Profit", "task_type": "regression", "compare_all": True},
    )
    assert train.status_code == 200
    trained = train.json()["result"]
    assert len(trained["model_comparison"]) == 3
    assert "r2_score" in trained["metrics"]

    # Live prediction using trained model
    sample_input = {col: 1500 for col in trained["feature_columns"]}
    if "Category" in sample_input:
        sample_input["Category"] = "Technology"
    if "Region" in sample_input:
        sample_input["Region"] = "North"
    if "OrderDate" in sample_input:
        sample_input["OrderDate"] = "2026-01-01"

    pred = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/predict",
        json={"model_name": trained["model_name"], "input_data": sample_input},
    )
    assert pred.status_code == 200
    assert isinstance(pred.json()["prediction"], (int, float))

    forecast = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/forecast",
        json={"date_column": "OrderDate", "metric_column": "Sales", "periods": 4},
    )
    assert forecast.status_code == 200
    assert len(forecast.json()["result"]["forecast"]) == 4

    segment = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/segment",
        json={"n_clusters": 3},
    )
    assert segment.status_code == 200
    assert len(segment.json()["result"]["segments"]) == 3

    anomalies = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/anomalies",
        json={"contamination": 0.05},
    )
    assert anomalies.status_code == 200
    assert anomalies.json()["result"]["total_records"] == 36


def test_report_exports_csv_excel_pdf(client, sample_dataset_id):
    csv_res = client.get(f"/api/datasets/{sample_dataset_id}/export/csv")
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]

    xlsx_res = client.get(f"/api/datasets/{sample_dataset_id}/export/excel")
    assert xlsx_res.status_code == 200
    assert "spreadsheetml" in xlsx_res.headers["content-type"]
    assert len(xlsx_res.content) > 500

    pdf_res = client.get(f"/api/datasets/{sample_dataset_id}/export/pdf")
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content[:4] == b"%PDF"


def test_dashboard_stats_and_history_crud(client, sample_dataset_id):
    stats = client.get("/api/dashboard/stats")
    assert stats.status_code == 200
    data = stats.json()
    assert data["total_datasets"] >= 1
    assert data["analyses_completed"] >= 5
    assert data["ai_insights"] >= 1
    assert data["ml_predictions"] >= 4
    assert len(data["recent_activity"]) > 0

    hist = client.get(f"/api/history?dataset_id={sample_dataset_id}")
    assert hist.status_code == 200
    items = hist.json()["history"]
    assert len(items) >= 5

    first_id = items[0]["id"]
    del_res = client.delete(f"/api/history/{first_id}")
    assert del_res.status_code == 200


def test_sql_read_only_security():
    with pytest.raises(ValueError):
        validate_sql_query("DROP TABLE datasets")
    with pytest.raises(ValueError):
        validate_sql_query("SELECT * FROM pg_catalog.pg_tables")
    with pytest.raises(ValueError):
        validate_sql_query("SELECT * FROM datasets; DELETE FROM datasets")
    assert validate_sql_query("SELECT id, filename FROM datasets LIMIT 5")
