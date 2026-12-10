
import numpy as np
import pandas as pd

from backend.ml_engine.task_detector import suggest_task_type
from backend.ml_engine.trainer import train_prediction_model


np.random.seed(42)


# =====================================
# TEST 1: REGRESSION
# =====================================

print("\n========== REGRESSION TEST ==========")

regression_df = pd.DataFrame({

    "Experience": np.random.randint(1, 15, 100),

    "Age": np.random.randint(22, 55, 100),

    "Department": np.random.choice(
        ["IT", "HR", "Finance"],
        100
    ),

    "Salary": np.random.randint(25000, 100000, 100)

})


print("\nTask suggestion:")

print(
    suggest_task_type(
        regression_df,
        "Salary"
    )
)


regression_result = train_prediction_model(

    df=regression_df,

    dataset_id="test_regression",

    target_column="Salary",

    task_type="regression",

    model_name="random_forest_regressor"

)


print("\nRegression results:")

print(regression_result)


# =====================================
# TEST 2: CLASSIFICATION
# =====================================

print("\n========== CLASSIFICATION TEST ==========")

classification_df = pd.DataFrame({

    "Age": np.random.randint(22, 55, 120),

    "Salary": np.random.randint(20000, 100000, 120),

    "Experience": np.random.randint(1, 20, 120),

    "Department": np.random.choice(
        ["IT", "HR", "Finance"],
        120
    ),

    "Attrition": np.random.choice(
        ["Yes", "No"],
        120
    )

})


print("\nTask suggestion:")

print(
    suggest_task_type(
        classification_df,
        "Attrition"
    )
)


classification_result = train_prediction_model(

    df=classification_df,

    dataset_id="test_classification",

    target_column="Attrition",

    task_type="classification",

    model_name="random_forest_classifier"

)


print("\nClassification results:")

print(classification_result)


print("\nAll Module 8 basic tests completed.")
