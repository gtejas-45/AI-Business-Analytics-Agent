
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

from sklearn.model_selection import train_test_split

from sklearn.linear_model import LinearRegression, LogisticRegression

from sklearn.ensemble import (
    RandomForestRegressor,
    RandomForestClassifier,
    GradientBoostingRegressor,
    GradientBoostingClassifier
)

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

MODEL_DIR = PROJECT_ROOT / "trained_models"

MODEL_DIR.mkdir(
    parents=True,
    exist_ok=True
)


REGRESSION_MODELS = {
    "linear_regression": LinearRegression(),

    "random_forest_regressor": RandomForestRegressor(
        n_estimators=100,
        random_state=42,
        n_jobs=-1
    ),

    "gradient_boosting_regressor": GradientBoostingRegressor(
        n_estimators=100,
        random_state=42
    )
}


CLASSIFICATION_MODELS = {
    "logistic_regression": LogisticRegression(
        max_iter=1000,
        random_state=42
    ),

    "random_forest_classifier": RandomForestClassifier(
        n_estimators=100,
        random_state=42,
        n_jobs=-1
    ),

    "gradient_boosting_classifier": GradientBoostingClassifier(
        n_estimators=100,
        random_state=42
    )
}


def train_prediction_model(
    df,
    dataset_id,
    target_column,
    task_type,
    model_name,
    feature_columns=None,
    test_size=0.2
):

    # ------------------------------------
    # 1. Validate input
    # ------------------------------------

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if target_column not in df.columns:
        raise ValueError("Target column does not exist.")

    if task_type not in ["regression", "classification"]:
        raise ValueError(
            "Task type must be regression or classification."
        )

    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1.")

    if df.columns.duplicated().any():
        raise ValueError("Dataset has duplicate column names.")

    # ------------------------------------
    # 2. Select features and target
    # ------------------------------------

    if feature_columns is None:

        feature_columns = [
            column
            for column in df.columns
            if column != target_column
        ]

    else:

        if not feature_columns:
            raise ValueError("At least one feature is required.")

        if len(feature_columns) != len(set(feature_columns)):
            raise ValueError("Duplicate feature names are not allowed.")

        invalid_columns = [
            column
            for column in feature_columns
            if column not in df.columns
        ]

        if invalid_columns:
            raise ValueError(
                f"Unknown feature columns: {invalid_columns}"
            )

        if target_column in feature_columns:
            raise ValueError(
                "Target column cannot also be a feature."
            )

    if not feature_columns:
        raise ValueError("No feature columns available.")

    # Remove rows with missing target
    working_df = df[feature_columns + [target_column]].copy()

    working_df = working_df.dropna(
        subset=[target_column]
    )

    # ------------------------------------
    # 3. Validate target
    # ------------------------------------

    if task_type == "regression":

        working_df[target_column] = pd.to_numeric(
            working_df[target_column],
            errors="coerce"
        )

        working_df = working_df.dropna(
            subset=[target_column]
        )

    if len(working_df) < 10:
        raise ValueError(
            "At least 10 valid records are required for this "
            "basic training workflow."
        )

    if working_df[target_column].nunique() < 2:
        raise ValueError(
            "Target must contain at least two unique values."
        )

    X = working_df[feature_columns]
    y = working_df[target_column]

    # ------------------------------------
    # 4. Remove entirely empty features
    # ------------------------------------

    non_empty_features = [
        column
        for column in X.columns
        if X[column].notna().any()
    ]

    if not non_empty_features:
        raise ValueError("All selected features are empty.")

    X = X[non_empty_features]

    # ------------------------------------
    # 5. Identify numerical and categorical
    # ------------------------------------

    numerical_columns = X.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_columns = X.select_dtypes(
        include=["object", "category", "bool", "string"]
    ).columns.tolist()

    if not numerical_columns and not categorical_columns:
        raise ValueError(
            "No supported numerical or categorical features found."
        )

    # ------------------------------------
    # 6. Numerical preprocessing
    # ------------------------------------

    numerical_pipeline = Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(strategy="median")
            ),
            (
                "scaler",
                StandardScaler()
            )
        ]
    )

    # ------------------------------------
    # 7. Categorical preprocessing
    # ------------------------------------

    categorical_pipeline = Pipeline(
        steps=[
            (
                "imputer",
                SimpleImputer(strategy="most_frequent")
            ),
            (
                "encoder",
                OneHotEncoder(handle_unknown="ignore")
            )
        ]
    )

    # ------------------------------------
    # 8. Combine preprocessing
    # ------------------------------------

    transformers = []

    if numerical_columns:
        transformers.append(
            (
                "numerical",
                numerical_pipeline,
                numerical_columns
            )
        )

    if categorical_columns:
        transformers.append(
            (
                "categorical",
                categorical_pipeline,
                categorical_columns
            )
        )

    preprocessor = ColumnTransformer(
        transformers=transformers
    )

    # ------------------------------------
    # 9. Select model
    # ------------------------------------

    if task_type == "regression":

        if model_name not in REGRESSION_MODELS:
            raise ValueError(
                "Unsupported regression model."
            )

        model = clone(REGRESSION_MODELS[model_name])

    else:

        if model_name not in CLASSIFICATION_MODELS:
            raise ValueError(
                "Unsupported classification model."
            )

        model = clone(CLASSIFICATION_MODELS[model_name])

    # ------------------------------------
    # 10. Train-test split
    # ------------------------------------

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

    # ------------------------------------
    # 11. Create complete ML pipeline
    # ------------------------------------

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", model)
        ]
    )

    # Fit preprocessing and model on training data only
    pipeline.fit(
        X_train,
        y_train
    )

    # Predict using test data
    predictions = pipeline.predict(X_test)

    # ------------------------------------
    # 12. Evaluate model
    # ------------------------------------

    if task_type == "regression":

        rmse = np.sqrt(
            mean_squared_error(y_test, predictions)
        )

        metrics = {
            "mae": round(
                float(mean_absolute_error(y_test, predictions)), 4
            ),
            "rmse": round(float(rmse), 4),
            "r2_score": round(
                float(r2_score(y_test, predictions)), 4
            )
        }

    else:

        metrics = {
            "accuracy": round(
                float(accuracy_score(y_test, predictions)), 4
            ),
            "precision_weighted": round(
                float(
                    precision_score(
                        y_test,
                        predictions,
                        average="weighted",
                        zero_division=0
                    )
                ), 4
            ),
            "recall_weighted": round(
                float(
                    recall_score(
                        y_test,
                        predictions,
                        average="weighted",
                        zero_division=0
                    )
                ), 4
            ),
            "f1_weighted": round(
                float(
                    f1_score(
                        y_test,
                        predictions,
                        average="weighted",
                        zero_division=0
                    )
                ), 4
            ),
            "confusion_matrix": confusion_matrix(
                y_test,
                predictions
            ).tolist(),
            "classification_report": classification_report(
                y_test,
                predictions,
                output_dict=True,
                zero_division=0
            )
        }

    # ------------------------------------
    # 13. Save trained model
    # ------------------------------------

    dataset_model_dir = MODEL_DIR / str(dataset_id)

    dataset_model_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    model_path = dataset_model_dir / (
        model_name + ".joblib"
    )

    joblib.dump(
        {
            "pipeline": pipeline,
            "target_column": target_column,
            "feature_columns": non_empty_features,
            "task_type": task_type,
            "model_name": model_name
        },
        model_path
    )

    # ------------------------------------
    # 14. Return results
    # ------------------------------------

    return {
        "dataset_id": str(dataset_id),
        "target_column": target_column,
        "task_type": task_type,
        "model_name": model_name,
        "training_rows": len(X_train),
        "testing_rows": len(X_test),
        "feature_columns": non_empty_features,
        "metrics": metrics,
        "model_path": str(model_path)
    }
