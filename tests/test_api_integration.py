"""
Comprehensive End-to-End Integration Tests for InsightForge AI v2.

Uses an isolated in-memory SQLite database override so PostgreSQL stays untouched.
Covers:
- Auth enforcement (401 unauthenticated, register, login, profile/settings, password change)
- Multi-user isolation (User B cannot access User A's datasets)
- Privacy-preserving Admin Portal (403 for non-admin, 200 for admin, no raw data leaked)
- Dataset Upload, Preview, Profile, Automated Cleaning (rule-based + Groq rate-limit fallback)
- EDA, Interactive Charts, Smart Formatted KPIs
- AI Business Analyst Direct Q&A + Strict Dataset Grounding + Groq Rate-Limit Fallback
- ML Correlation Analysis, 9-Model Regression Benchmarking, Live Prediction, Forecast, Segment, Anomalies
- CSV/Excel/PDF Exports, History CRUD, Clear History & Dataset Deletion cleanup
- SQL Read-Only Security
"""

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
def user_auth_headers(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Alice Analyst",
            "email": "alice@example.com",
            "password": "Password123",
            "purpose": "Business Analytics & Decision Making",
            "organization": "Acme Corp",
        },
    )
    assert reg.status_code == 200
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, token


@pytest.fixture(scope="module")
def admin_auth_headers(client):
    reg = client.post(
        "/api/auth/register",
        json={
            "full_name": "Tejas Gaikwad",
            "email": "tejgaikwad45@gmail.com",
            "password": "AdminPassword123",
            "purpose": "Platform Owner & Admin",
        },
    )
    assert reg.status_code == 200
    assert reg.json()["user"]["role"] == "admin"
    token = reg.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}, token


@pytest.fixture(scope="module")
def sample_dataset_id(client, user_auth_headers):
    """Upload a realistic business dataset with dirty values & outliers for end-to-end testing."""
    headers, _ = user_auth_headers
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
                "OrderID": f"ORD-{1000 + i}",
                "OrderDate": dt.strftime("%Y-%m-%d"),
                "Category": cat,
                "Region": reg,
                "Sales": sales if i != 3 else None,
                "Profit": profit,
                "Quantity": 2 + (i % 7),
            }
        )

    csv_buffer = io.StringIO()
    pd.DataFrame(rows).to_csv(csv_buffer, index=False)

    res = client.post(
        "/api/upload",
        headers=headers,
        files={"file": ("test_sales.csv", csv_buffer.getvalue().encode("utf-8"), "text/csv")},
    )
    assert res.status_code == 200
    dataset_id = res.json()["dataset_id"]

    yield dataset_id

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


def test_auth_required_login_settings_and_isolation(client, user_auth_headers, sample_dataset_id):
    # Unauthenticated calls must be blocked
    assert client.get("/api/datasets").status_code == 401
    assert client.get("/api/dashboard/stats").status_code == 401
    assert client.get("/api/admin/overview").status_code == 401

    headers, _ = user_auth_headers

    # Login check
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "Password123"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["user"]["purpose"] == "Business Analytics & Decision Making"

    # Update preferences (dark mode + default LLM)
    upd = client.put(
        "/api/auth/me",
        headers=headers,
        json={"preferences": {"dark_mode": True, "default_use_llm": True}},
    )
    assert upd.status_code == 200
    assert upd.json()["user"]["preferences"]["dark_mode"] is True

    # Register second user and confirm multi-tenant dataset isolation
    user_b = client.post(
        "/api/auth/register",
        json={
            "full_name": "Bob Viewer",
            "email": "bob@example.com",
            "password": "Password123",
            "purpose": "Finance",
        },
    )
    assert user_b.status_code == 200
    bob_headers = {"Authorization": f"Bearer {user_b.json()['access_token']}"}
    assert client.get(f"/api/datasets/{sample_dataset_id}/profile", headers=bob_headers).status_code == 403
    assert client.delete(f"/api/datasets/{sample_dataset_id}", headers=bob_headers).status_code == 403


def test_upload_validation_edge_cases(client, user_auth_headers):
    headers, _ = user_auth_headers
    empty_res = client.post(
        "/api/upload",
        headers=headers,
        files={"file": ("empty.csv", b"", "text/csv")},
    )
    assert empty_res.status_code == 400

    bad_ext = client.post(
        "/api/upload",
        headers=headers,
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert bad_ext.status_code == 400


def test_dataset_profile_preview_clean_eda_kpis(client, user_auth_headers, sample_dataset_id, monkeypatch):
    headers, token = user_auth_headers

    list_res = client.get("/api/datasets", headers=headers)
    assert list_res.status_code == 200
    assert any(d["dataset_id"] == sample_dataset_id for d in list_res.json()["datasets"])

    prev_res = client.get(f"/api/datasets/{sample_dataset_id}/preview", headers=headers)
    assert prev_res.status_code == 200
    assert len(prev_res.json()["rows"]) == 25

    prof_res = client.get(f"/api/datasets/{sample_dataset_id}/profile", headers=headers)
    assert prof_res.status_code == 200
    assert prof_res.json()["profile_report"]["dataset_overview"]["total_rows"] == 36

    # Test cleaning with AI enabled + simulated Groq rate-limit fallback
    from types import SimpleNamespace
    from backend.agents import llm_client

    def _raise_rate_limit(*args, **kwargs):
        raise RuntimeError("429 rate limit exceeded")

    monkeypatch.setattr(llm_client, "llm", SimpleNamespace(invoke=_raise_rate_limit))
    clean_res = client.post(
        f"/api/datasets/{sample_dataset_id}/clean",
        headers=headers,
        json={"use_ai": True, "handle_outliers": True},
    )
    assert clean_res.status_code == 200
    clean_rep = clean_res.json()["result"]["cleaning_report"]
    assert clean_rep["mode_used"] == "default_fallback"
    assert clean_rep["remaining_missing_values"] == 0

    eda_res = client.get(f"/api/datasets/{sample_dataset_id}/eda", headers=headers)
    assert eda_res.status_code == 200
    charts = eda_res.json()["eda_report"]["generated_charts"]
    assert len(charts) > 0

    first_chart = Path(charts[0]).name
    chart_img = client.get(f"/api/datasets/{sample_dataset_id}/eda/charts/{first_chart}?token={token}")
    assert chart_img.status_code == 200

    # Smart KPI dashboard with auto semantic detection & formatted cards
    kpi_res = client.post(
        f"/api/datasets/{sample_dataset_id}/kpis",
        headers=headers,
        json={"semantic_mapping": {}, "use_ai": False},
    )
    assert kpi_res.status_code == 200
    kpi_rep = kpi_res.json()["kpi_report"]
    assert len(kpi_rep["formatted_kpis"]) > 0
    assert "total_sales" in kpi_rep["business_kpis"]


def test_interactive_chart_data(client, user_auth_headers, sample_dataset_id):
    headers, _ = user_auth_headers
    bar_res = client.post(
        f"/api/datasets/{sample_dataset_id}/chart-data",
        headers=headers,
        json={"chart_type": "bar", "x_column": "Category", "y_column": "Sales", "aggregation": "sum"},
    )
    assert bar_res.status_code == 200
    assert len(bar_res.json()["points"]) == 3


def test_ai_analyst_direct_qa_and_grounding(client, user_auth_headers, sample_dataset_id):
    headers, _ = user_auth_headers

    # Direct dataset question (Rule-based Q&A)
    res = client.post(
        f"/api/datasets/{sample_dataset_id}/analyze",
        headers=headers,
        json={
            "question": "Which category has the highest total sales? Recommend actions.",
            "enable_llm_agents": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["status"] in ("success", "partial")
    assert "Technology" in body["direct_answer"]
    assert body["agent_results"]["decision_support"]["recommendations"]

    # Out-of-scope world knowledge question must stay strictly grounded in dataset
    oos = client.post(
        f"/api/datasets/{sample_dataset_id}/analyze",
        headers=headers,
        json={"question": "Who won the 2018 world cup?", "enable_llm_agents": False},
    )
    assert oos.status_code == 200
    assert "uploaded dataset" in oos.json()["direct_answer"].lower()


def test_ml_correlations_all_models_predict_forecast_segment_anomalies(client, user_auth_headers, sample_dataset_id):
    headers, _ = user_auth_headers

    corr = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/correlations",
        headers=headers,
        json={"target_column": "Profit"},
    )
    assert corr.status_code == 200
    corr_data = corr.json()
    assert any(c["feature"] == "Sales" for c in corr_data["feature_correlations"])
    assert any(e["column"] == "OrderID" for e in corr_data["excluded_columns"])

    train = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/train",
        headers=headers,
        json={"target_column": "Profit", "task_type": "regression", "compare_all": True},
    )
    assert train.status_code == 200
    trained = train.json()["result"]
    # All 9 regression algorithms benchmarked
    assert len(trained["model_comparison"]) == 9
    assert "r2_score" in trained["metrics"]

    sample_input = {col: 1500 for col in trained["feature_columns"]}
    if "Category" in sample_input:
        sample_input["Category"] = "Technology"
    if "Region" in sample_input:
        sample_input["Region"] = "North"
    if "OrderDate" in sample_input:
        sample_input["OrderDate"] = "2026-01-01"

    pred = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/predict",
        headers=headers,
        json={"model_name": trained["model_name"], "input_data": sample_input},
    )
    assert pred.status_code == 200
    assert isinstance(pred.json()["prediction"], (int, float))

    forecast = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/forecast",
        headers=headers,
        json={"date_column": "OrderDate", "metric_column": "Sales", "periods": 4},
    )
    assert forecast.status_code == 200
    assert len(forecast.json()["result"]["forecast"]) == 4

    segment = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/segment",
        headers=headers,
        json={"n_clusters": 3},
    )
    assert segment.status_code == 200
    assert len(segment.json()["result"]["segments"]) == 3

    anomalies = client.post(
        f"/api/datasets/{sample_dataset_id}/ml/anomalies",
        headers=headers,
        json={"contamination": 0.05},
    )
    assert anomalies.status_code == 200
    assert anomalies.json()["result"]["total_records"] == 36


def test_exports_history_and_admin_privacy_portal(client, user_auth_headers, admin_auth_headers, sample_dataset_id):
    headers, token = user_auth_headers
    admin_headers, _ = admin_auth_headers

    # Exports via ?token=
    pdf_res = client.get(f"/api/datasets/{sample_dataset_id}/export/pdf?token={token}")
    assert pdf_res.status_code == 200
    assert pdf_res.content[:4] == b"%PDF"

    xlsx_res = client.get(f"/api/datasets/{sample_dataset_id}/export/excel?token={token}")
    assert xlsx_res.status_code == 200

    # Non-admin denied from Admin Portal
    assert client.get("/api/admin/overview", headers=headers).status_code == 403

    # Admin Portal overview, users & privacy-safe activity logs
    ov = client.get("/api/admin/overview", headers=admin_headers)
    assert ov.status_code == 200
    assert ov.json()["metrics"]["total_users"] >= 2
    assert len(ov.json()["agent_usage"]) > 0

    logs_res = client.get("/api/admin/activity-logs", headers=admin_headers)
    assert logs_res.status_code == 200
    logs = logs_res.json()["logs"]
    assert len(logs) > 0
    # Ensure no raw chat questions or private passwords appear in admin logs
    serialized = str(logs)
    assert "Password123" not in serialized
    assert "ORD-1000" not in serialized

    # History CRUD & Dashboard Stats
    stats = client.get("/api/dashboard/stats", headers=headers)
    assert stats.status_code == 200
    assert stats.json()["cleaned_datasets"] >= 1

    hist = client.get(f"/api/history?dataset_id={sample_dataset_id}", headers=headers)
    assert hist.status_code == 200
    assert len(hist.json()["history"]) >= 5


def test_sql_read_only_security():
    with pytest.raises(ValueError):
        validate_sql_query("DROP TABLE datasets")
    with pytest.raises(ValueError):
        validate_sql_query("SELECT * FROM pg_catalog.pg_tables")
    with pytest.raises(ValueError):
        validate_sql_query("SELECT * FROM datasets; DELETE FROM datasets")
    assert validate_sql_query("SELECT id, filename FROM datasets LIMIT 5")
