
import numpy as np
import pandas as pd

from backend.agents.ml_prediction_agent import (
    run_ml_prediction_agent
)


print("\n========== ML PREDICTION AGENT TEST ==========")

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


# ------------------------------------------
# TEST 1: TASK CONFIRMATION
# ------------------------------------------

print("\n1. Testing task confirmation...")

confirmation_result = run_ml_prediction_agent(

    df=df,

    dataset_id="agent_test_dataset",

    target_column="sales"

)

print(confirmation_result)

assert confirmation_result["status"] == "confirmation_required"

print("TASK CONFIRMATION TEST PASSED")


# ------------------------------------------
# TEST 2: MODEL TRAINING
# ------------------------------------------

print("\n2. Testing model training...")

result = run_ml_prediction_agent(

    df=df,

    dataset_id="agent_test_dataset",

    target_column="sales",

    task_type="regression",

    model_name="random_forest_regressor",

    confirm_task=True

)

print("\nAgent result:")

print("Status:", result["status"])

print("Task:", result["task_type"])

print("Model:", result["model_name"])

print("Metrics:", result["metrics"])

print("Feature importance:")

print(result["explainability"]["summary"])

assert result["status"] == "success"

assert result["metrics"] is not None

assert result["explainability"] is not None

print("\nML PREDICTION AGENT TEST PASSED")

print("\n========== TEST COMPLETED ==========")
