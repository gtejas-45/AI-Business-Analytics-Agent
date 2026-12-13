
import numpy as np
import pandas as pd
import joblib

from pathlib import Path
from sklearn.model_selection import train_test_split

from backend.ml_engine.trainer import train_prediction_model
from backend.ml_engine.explainability import explain_model
from backend.ml_engine.anomaly_detection import detect_anomalies
from backend.ml_engine.task_detector import suggest_task_type


print("\n========== ML ENGINE INTEGRATION TEST ==========")


# ==================================================
# 1. CREATE SAMPLE BUSINESS DATASET
# ==================================================

print("\n1. Creating sample business dataset...")

np.random.seed(42)

records = 200

df = pd.DataFrame({

    "advertising_budget": np.random.randint(1000, 10000, records),

    "marketing_spend": np.random.randint(500, 5000, records),

    "customer_visits": np.random.randint(50, 500, records),

    "region": np.random.choice(
        ["North", "South", "East", "West"],
        records
    )

})

df["sales"] = (
    df["advertising_budget"] * 2.5
    + df["marketing_spend"] * 1.8
    + df["customer_visits"] * 10
    + np.random.normal(0, 500, records)
)

df["sales"] = df["sales"].round(2)

df["customer_segment"] = np.where(
    df["sales"] > df["sales"].median(),
    "High Value",
    "Standard"
)

# Add missing values to test preprocessing
df.loc[5, "marketing_spend"] = np.nan
df.loc[15, "region"] = None

print("Dataset created successfully.")
print("Dataset shape:", df.shape)


# ==================================================
# 2. TEST TASK DETECTOR
# ==================================================

print("\n2. Testing task detector...")

regression_task = suggest_task_type(
    df,
    "sales"
)

classification_task = suggest_task_type(
    df,
    "customer_segment"
)

print("Regression suggestion:", regression_task)
print("Classification suggestion:", classification_task)

assert regression_task["suggested_task_type"] == "regression"
assert classification_task["suggested_task_type"] == "classification"

print("TASK DETECTOR TEST PASSED")


# ==================================================
# 3. TEST REGRESSION MODEL
# ==================================================

print("\n3. Testing regression model training...")

features = [
    "advertising_budget",
    "marketing_spend",
    "customer_visits",
    "region"
]

regression_result = train_prediction_model(
    df=df,
    dataset_id="ml_test_regression",
    target_column="sales",
    task_type="regression",
    model_name="random_forest_regressor",
    feature_columns=features
)

print("Regression metrics:")
print(regression_result["metrics"])

print("Regression model path:")
print(regression_result["model_path"])

assert regression_result["training_rows"] > 0
assert regression_result["testing_rows"] > 0

print("REGRESSION TEST PASSED")


# ==================================================
# 4. TEST CLASSIFICATION MODEL
# ==================================================

print("\n4. Testing classification model training...")

classification_result = train_prediction_model(
    df=df,
    dataset_id="ml_test_classification",
    target_column="customer_segment",
    task_type="classification",
    model_name="random_forest_classifier",
    feature_columns=features
)

print("Classification metrics:")
print(classification_result["metrics"])

print("Classification model path:")
print(classification_result["model_path"])

assert classification_result["training_rows"] > 0
assert classification_result["testing_rows"] > 0

print("CLASSIFICATION TEST PASSED")


# ==================================================
# 5. TEST SAVED MODEL LOADING
# ==================================================

print("\n5. Testing saved model loading...")

model_path = Path(
    regression_result["model_path"]
)

saved_model = joblib.load(model_path)

pipeline = saved_model["pipeline"]

assert "pipeline" in saved_model

print("Saved model loaded successfully.")
print("Target:", saved_model["target_column"])
print("Model:", saved_model["model_name"])

print("MODEL LOADING TEST PASSED")


# ==================================================
# 6. TEST MODEL EXPLAINABILITY
# ==================================================

print("\n6. Testing model explainability...")

# Recreate the same regression test split
# used by trainer.py.

working_df = df[features + ["sales"]].copy()

working_df = working_df.dropna(
    subset=["sales"]
)

working_df["sales"] = pd.to_numeric(
    working_df["sales"],
    errors="coerce"
)

working_df = working_df.dropna(
    subset=["sales"]
)

X = working_df[features]
y = working_df["sales"]

X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.2,
    random_state=42
)

explanation = explain_model(
    pipeline=pipeline,
    X_test=X_test,
    y_test=y_test,
    n_repeats=5,
    top_n=5
)

print("\nExplainability summary:")
print(explanation["summary"])

print("\nFeature importance:")
print(explanation["feature_importance"])

assert not explanation["feature_importance"].empty

print("EXPLAINABILITY TEST PASSED")


# ==================================================
# 7. TEST ANOMALY DETECTION
# ==================================================

print("\n7. Testing anomaly detection...")

anomaly_df = pd.DataFrame({

    "sales": np.random.normal(5000, 500, 200),

    "profit": np.random.normal(1000, 150, 200),

    "orders": np.random.randint(10, 100, 200)

})

# Insert unusual records
anomaly_df.loc[195, "sales"] = 50000
anomaly_df.loc[196, "profit"] = -20000
anomaly_df.loc[197, "orders"] = 1000

anomaly_report, anomaly_results = detect_anomalies(
    df=anomaly_df,
    contamination=0.05
)

print("\nAnomaly report:")
print(anomaly_report)

print("\nMost unusual records:")
print(anomaly_results.head(10))

assert anomaly_report["total_records"] == 200
assert anomaly_report["anomaly_count"] > 0

print("ANOMALY DETECTION TEST PASSED")


# ==================================================
# 8. FINAL TEST SUMMARY
# ==================================================

print("\n========== ML ENGINE TEST SUMMARY ==========")

print("Task detector: PASSED")
print("Regression training: PASSED")
print("Classification training: PASSED")
print("Model loading: PASSED")
print("Model explainability: PASSED")
print("Anomaly detection: PASSED")

print("\nML ENGINE INTEGRATION TEST SUCCESSFUL")
