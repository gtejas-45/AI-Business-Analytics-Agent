
import numpy as np
import pandas as pd
import joblib

from sklearn.model_selection import train_test_split

from backend.ml_engine.trainer import train_prediction_model

from backend.ml_engine.explainability import explain_model

from backend.ml_engine.anomaly_detection import detect_anomalies


np.random.seed(42)


# ============================================
# TEST 1: CREATE BUSINESS DATASET
# ============================================

print("\n========== CREATING BUSINESS DATA ==========")

number_of_records = 150

experience = np.random.randint(
    1, 20, number_of_records
)

age = np.random.randint(
    22, 55, number_of_records
)

department = np.random.choice(
    ["IT", "HR", "Finance"],
    number_of_records
)

noise = np.random.normal(
    0, 3000, number_of_records
)

salary = (
    25000
    + experience * 3500
    + age * 500
    + noise
)

business_df = pd.DataFrame({

    "Age": age,

    "Experience": experience,

    "Department": department,

    "Salary": salary

})

# Add some missing values
business_df.loc[5, "Age"] = np.nan
business_df.loc[12, "Department"] = np.nan

print(business_df.head())


# ============================================
# TEST 2: TRAIN REGRESSION MODEL
# ============================================

print("\n========== TRAINING REGRESSION MODEL ==========")

training_result = train_prediction_model(

    df=business_df,

    dataset_id="module9_test",

    target_column="Salary",

    task_type="regression",

    model_name="random_forest_regressor"

)

print("\nTraining result:")

print(training_result)


# ============================================
# TEST 3: LOAD SAVED MODEL
# ============================================

print("\n========== LOADING SAVED MODEL ==========")

model_path = training_result["model_path"]

saved_data = joblib.load(model_path)

pipeline = saved_data["pipeline"]

print("Saved model loaded successfully.")


# ============================================
# TEST 4: EXPLAIN MODEL
# ============================================

print("\n========== MODEL EXPLAINABILITY ==========")

X = business_df[
    ["Age", "Experience", "Department"]
]

y = business_df["Salary"]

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

    n_repeats=10,

    scoring="r2",

    top_n=5

)

print("\nFeature importance summary:")

print(explanation["summary"])

print("\nFeature importance details:")

print(explanation["feature_importance"])


# ============================================
# TEST 5: ANOMALY DETECTION
# ============================================

print("\n========== ANOMALY DETECTION ==========")

anomaly_df = pd.DataFrame({

    "Transaction_Amount": np.random.normal(
        1000, 200, 150
    ),

    "Items_Count": np.random.randint(
        1, 10, 150
    ),

    "Customer_Age": np.random.randint(
        18, 70, 150
    )

})

# Add unusual records for testing
anomaly_df.loc[0, "Transaction_Amount"] = 10000
anomaly_df.loc[1, "Transaction_Amount"] = 15000
anomaly_df.loc[2, "Items_Count"] = 100

anomaly_report, anomaly_results = detect_anomalies(

    df=anomaly_df,

    feature_columns=[
        "Transaction_Amount",
        "Items_Count",
        "Customer_Age"
    ],

    contamination=0.05

)

print("\nAnomaly report:")

print(anomaly_report)

print("\nTop unusual records:")

print(anomaly_results.head(10))


# ============================================
# TEST 6: DISPLAY FINAL RESULT
# ============================================

print("\n========== MODULE 9 TEST COMPLETED ==========")

print("Model explainability: Successful")

print("Anomaly detection: Successful")
