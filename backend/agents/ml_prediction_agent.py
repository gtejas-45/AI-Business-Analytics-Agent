
import joblib
import pandas as pd
import numpy as np

from sklearn.model_selection import train_test_split

from backend.ml_engine.task_detector import suggest_task_type
from backend.ml_engine.trainer import train_prediction_model
from backend.ml_engine.explainability import explain_model


# ==================================================
# DEFAULT MODEL SELECTION
# ==================================================

DEFAULT_MODELS = {

    "regression": "random_forest_regressor",

    "classification": "random_forest_classifier"

}


# ==================================================
# HELPER FUNCTION
# PREPARE DATA FOR EXPLAINABILITY
# ==================================================

def prepare_test_data(
    df,
    target_column,
    feature_columns,
    task_type,
    test_size
):

    working_df = df[
        feature_columns + [target_column]
    ].copy()

    # Remove rows with missing target
    working_df = working_df.dropna(
        subset=[target_column]
    )

    # Convert regression target to numeric
    if task_type == "regression":

        working_df[target_column] = pd.to_numeric(
            working_df[target_column],
            errors="coerce"
        )

        working_df = working_df.dropna(
            subset=[target_column]
        )

    X = working_df[feature_columns]

    y = working_df[target_column]

    # Match the training split strategy
    stratify_values = None

    if task_type == "classification":

        class_counts = y.value_counts()

        if (
            len(class_counts) >= 2
            and class_counts.min() >= 2
            and int(np.ceil(len(y) * test_size)) >= len(class_counts)
            and int(np.floor(len(y) * (1 - test_size))) >= len(class_counts)
        ):

            stratify_values = y

    X_train, X_test, y_train, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        random_state=42,
        stratify=stratify_values
    )

    return X_test, y_test


# ==================================================
# MAIN ML PREDICTION AGENT
# ==================================================

def run_ml_prediction_agent(
    df,
    dataset_id,
    target_column,
    task_type=None,
    model_name=None,
    feature_columns=None,
    confirm_task=False,
    test_size=0.2,
    run_explainability=True
):

    # ------------------------------------------
    # 1. VALIDATE INPUT
    # ------------------------------------------

    if not isinstance(df, pd.DataFrame):

        raise TypeError(
            "Input must be a Pandas DataFrame."
        )

    if df.empty:

        raise ValueError(
            "Dataset is empty."
        )

    if not isinstance(dataset_id, str) or not dataset_id.strip():

        raise ValueError(
            "A valid dataset_id is required."
        )

    if target_column not in df.columns:

        raise ValueError(
            f"Target column '{target_column}' does not exist."
        )

    if not 0 < test_size < 1:

        raise ValueError(
            "test_size must be between 0 and 1."
        )

    # ------------------------------------------
    # 2. DETECT SUGGESTED TASK TYPE
    # ------------------------------------------

    task_suggestion = suggest_task_type(
        df,
        target_column
    )

    suggested_task = task_suggestion[
        "suggested_task_type"
    ]

    print("\n========== ML PREDICTION AGENT ==========")

    print("\nTarget column:", target_column)

    print("Suggested task:", suggested_task)

    # ------------------------------------------
    # 3. CHECK TASK TYPE
    # ------------------------------------------

    if task_type is None:

        task_type = suggested_task

    if task_type not in [
        "regression",
        "classification"
    ]:

        raise ValueError(
            "Task type must be regression or classification."
        )

    # ------------------------------------------
    # 4. REQUIRE USER CONFIRMATION
    # ------------------------------------------

    if not confirm_task:

        return {

            "status": "confirmation_required",

            "message": (
                "Please confirm the prediction task "
                "before model training."
            ),

            "target_column": target_column,

            "suggested_task_type": suggested_task,

            "selected_task_type": task_type,

            "task_suggestion": task_suggestion

        }

    print("\nTask type confirmed:", task_type)

    # ------------------------------------------
    # 5. SELECT MODEL
    # ------------------------------------------

    if model_name is None:

        model_name = DEFAULT_MODELS[task_type]

    print("\nSelected model:", model_name)

    # ------------------------------------------
    # 6. TRAIN MODEL
    # ------------------------------------------

    print("\nTraining prediction model...")

    training_result = train_prediction_model(

        df=df,

        dataset_id=dataset_id,

        target_column=target_column,

        task_type=task_type,

        model_name=model_name,

        feature_columns=feature_columns,

        test_size=test_size

    )

    print("Model training completed.")

    # ------------------------------------------
    # 7. LOAD SAVED MODEL
    # ------------------------------------------

    model_path = training_result["model_path"]

    saved_model = joblib.load(
        model_path
    )

    pipeline = saved_model["pipeline"]

    actual_features = saved_model["feature_columns"]

    # ------------------------------------------
    # 8. MODEL EXPLAINABILITY
    # ------------------------------------------

    explainability_result = None

    if run_explainability:

        print("\nCalculating feature importance...")

        X_test, y_test = prepare_test_data(

            df=df,

            target_column=target_column,

            feature_columns=actual_features,

            task_type=task_type,

            test_size=test_size

        )

        explainability_result = explain_model(

            pipeline=pipeline,

            X_test=X_test,

            y_test=y_test,

            n_repeats=5,

            top_n=10

        )

        print("Feature importance calculated.")

    # ------------------------------------------
    # 9. PREPARE FINAL RESPONSE
    # ------------------------------------------

    result = {

        "status": "success",

        "dataset_id": str(dataset_id),

        "target_column": target_column,

        "task_type": task_type,

        "task_suggestion": task_suggestion,

        "model_name": model_name,

        "training_rows": training_result["training_rows"],

        "testing_rows": training_result["testing_rows"],

        "feature_columns": actual_features,

        "metrics": training_result["metrics"],

        "model_path": model_path,

        "explainability": None

    }

    if explainability_result is not None:

        importance_df = explainability_result[
            "feature_importance"
        ]

        result["explainability"] = {

            "summary": explainability_result["summary"],

            "feature_importance": (
                importance_df.to_dict(orient="records")
            )

        }

    print("\nML PREDICTION AGENT COMPLETED")

    return result
