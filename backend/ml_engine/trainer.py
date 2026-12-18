"""
Multi-Model Machine Learning Training Engine for InsightForge AI.

Features:
- Expanded industry-standard Regression (9 algorithms) & Classification (8 algorithms),
  including Random Forest, Gradient Boosting, HistGradientBoosting (LightGBM-style),
  Extra Trees, Linear/Ridge/Lasso/Logistic Regression, Decision Tree, KNN, and SVC.
- Automatic ID/high-cardinality column exclusion when features are auto-selected so
  models do not overfit or explode dimensionality.
- Pickle-safe Datetime feature extraction (year, month, dayofweek) inside the pipeline.
- Dense OneHotEncoder (max_categories=25) so all tree, boosting, linear, and SVM models
  run reliably on any unknown dataset.
- Train vs Test metrics + 3-fold Cross-Validation score (when sample count permits)
  and Sample Actual vs Predicted diagnostics.
"""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.base import BaseEstimator, TransformerMixin, clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    ExtraTreesClassifier,
    ExtraTreesRegressor,
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Lasso, LinearRegression, LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsClassifier, KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor


PROJECT_ROOT = Path(__file__).resolve().parents[2]
MODEL_DIR = PROJECT_ROOT / "trained_models"
MODEL_DIR.mkdir(parents=True, exist_ok=True)


class DateFeatureExtractor(BaseEstimator, TransformerMixin):
    """
    Scikit-Learn compatible transformer that extracts numeric calendar features
    (year, month, dayofweek) from datetime or date-formatted string columns.
    """

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        df_in = pd.DataFrame(X)
        out_cols = []
        for col in df_in.columns:
            parsed = pd.to_datetime(df_in[col], errors="coerce")
            out_cols.append(parsed.dt.year.fillna(-1).astype(float).values)
            out_cols.append(parsed.dt.month.fillna(-1).astype(float).values)
            out_cols.append(parsed.dt.day_of_week.fillna(-1).astype(float).values)
        return np.column_stack(out_cols) if out_cols else np.empty((len(df_in), 0))


# Catalog of supported Regression models with metadata for UI display
REGRESSION_MODELS = {
    "random_forest_regressor": RandomForestRegressor(n_estimators=120, random_state=42, n_jobs=-1),
    "gradient_boosting_regressor": GradientBoostingRegressor(n_estimators=120, random_state=42),
    "hist_gradient_boosting_regressor": HistGradientBoostingRegressor(max_iter=150, random_state=42),
    "extra_trees_regressor": ExtraTreesRegressor(n_estimators=120, random_state=42, n_jobs=-1),
    "linear_regression": LinearRegression(),
    "ridge_regression": Ridge(alpha=1.0, random_state=42),
    "lasso_regression": Lasso(alpha=0.1, max_iter=3000, random_state=42),
    "decision_tree_regressor": DecisionTreeRegressor(max_depth=10, random_state=42),
    "knn_regressor": KNeighborsRegressor(n_neighbors=5),
}

# Catalog of supported Classification models
CLASSIFICATION_MODELS = {
    "random_forest_classifier": RandomForestClassifier(n_estimators=120, random_state=42, n_jobs=-1),
    "gradient_boosting_classifier": GradientBoostingClassifier(n_estimators=120, random_state=42),
    "hist_gradient_boosting_classifier": HistGradientBoostingClassifier(max_iter=150, random_state=42),
    "extra_trees_classifier": ExtraTreesClassifier(n_estimators=120, random_state=42, n_jobs=-1),
    "logistic_regression": LogisticRegression(max_iter=1500, random_state=42),
    "decision_tree_classifier": DecisionTreeClassifier(max_depth=10, random_state=42),
    "knn_classifier": KNeighborsClassifier(n_neighbors=5),
    "svc": SVC(kernel="rbf", probability=True, random_state=42),
}

# Human-readable catalog describing algorithm families & industry popularity
MODEL_CATALOG = {
    "regression": [
        {"value": "random_forest_regressor", "label": "Random Forest Regressor", "family": "Bagging Ensemble", "most_used": True, "best_for": "General tabular data, non-linear relationships"},
        {"value": "gradient_boosting_regressor", "label": "Gradient Boosting Regressor", "family": "Boosting Ensemble", "most_used": True, "best_for": "High accuracy on structured business metrics"},
        {"value": "hist_gradient_boosting_regressor", "label": "HistGradientBoosting (LightGBM-style)", "family": "Histogram Boosting", "most_used": True, "best_for": "Fast training on medium & large datasets"},
        {"value": "extra_trees_regressor", "label": "Extra Trees Regressor", "family": "Randomized Ensemble", "most_used": False, "best_for": "Variance reduction & noisy numeric data"},
        {"value": "linear_regression", "label": "Linear Regression (OLS)", "family": "Linear Model", "most_used": True, "best_for": "Simple linear trends & fast baseline"},
        {"value": "ridge_regression", "label": "Ridge Regression (L2)", "family": "Regularized Linear", "most_used": False, "best_for": "Correlated features (multicollinearity)"},
        {"value": "lasso_regression", "label": "Lasso Regression (L1)", "family": "Regularized Linear", "most_used": False, "best_for": "Automatic sparse feature selection"},
        {"value": "decision_tree_regressor", "label": "Decision Tree Regressor", "family": "Tree Model", "most_used": False, "best_for": "Interpretable rule-based thresholds"},
        {"value": "knn_regressor", "label": "K-Nearest Neighbors (KNN)", "family": "Instance-Based", "most_used": False, "best_for": "Local similarity patterns"},
    ],
    "classification": [
        {"value": "random_forest_classifier", "label": "Random Forest Classifier", "family": "Bagging Ensemble", "most_used": True, "best_for": "Most reliable general-purpose classifier"},
        {"value": "gradient_boosting_classifier", "label": "Gradient Boosting Classifier", "family": "Boosting Ensemble", "most_used": True, "best_for": "High predictive accuracy on churn/risk"},
        {"value": "hist_gradient_boosting_classifier", "label": "HistGradientBoosting Classifier", "family": "Histogram Boosting", "most_used": True, "best_for": "Fast boosting on large tabular datasets"},
        {"value": "extra_trees_classifier", "label": "Extra Trees Classifier", "family": "Randomized Ensemble", "most_used": False, "best_for": "Robust classification with many features"},
        {"value": "logistic_regression", "label": "Logistic Regression", "family": "Linear Classifier", "most_used": True, "best_for": "Fast interpretable probability baseline"},
        {"value": "decision_tree_classifier", "label": "Decision Tree Classifier", "family": "Tree Model", "most_used": False, "best_for": "Transparent if-else decision paths"},
        {"value": "knn_classifier", "label": "K-Nearest Neighbors (KNN)", "family": "Instance-Based", "most_used": False, "best_for": "Cluster-based class boundaries"},
        {"value": "svc", "label": "Support Vector Classifier (SVC)", "family": "Kernel Margin", "most_used": False, "best_for": "Complex non-linear decision margins"},
    ],
}


def detect_excluded_leakage_columns(df: pd.DataFrame, target_column: str) -> list[dict[str, str]]:
    """
    Identify ID columns, constant columns, or ultra-high-cardinality text columns
    that should be excluded automatically when selecting ML features.
    """
    excluded = []
    n_rows = max(len(df), 1)

    for col in df.columns:
        if col == target_column:
            continue
        col_lower = str(col).lower()
        s = df[col]
        nunique = int(s.nunique(dropna=True))

        if nunique <= 1:
            excluded.append({"column": str(col), "reason": "Constant value (zero variance)"})
            continue

        if any(tok in col_lower.split("_") or col_lower.endswith(tok) for tok in ["_id", "id", "uuid", "guid", "sku"]):
            if col_lower in {"id", "row_id", "order_id", "customer_id", "employee_id", "user_id", "transaction_id"} or "id" in col_lower.replace(" ", "_").split("_"):
                excluded.append({"column": str(col), "reason": "Identifier column (prevents overfitting)"})
                continue

        if pd.api.types.is_object_dtype(s) or pd.api.types.is_string_dtype(s):
            if nunique > 30 and (nunique / n_rows) > 0.85:
                # Preserve date columns; only exclude high-cardinality free text like Names/Addresses
                parsed = pd.to_datetime(s.dropna().head(20), errors="coerce")
                if parsed.notna().mean() < 0.7:
                    excluded.append({"column": str(col), "reason": "High-cardinality text column"})
    return excluded


def _detect_datetime_feature_columns(X: pd.DataFrame) -> list[str]:
    """Find datetime columns or date-formatted object columns among features."""
    dt_cols = X.select_dtypes(include=["datetime", "datetimetz"]).columns.tolist()
    for col in X.select_dtypes(include=["object", "string"]).columns:
        non_null = X[col].dropna()
        if len(non_null) < 3:
            continue
        name_hint = any(w in str(col).lower() for w in ["date", "time", "timestamp"])
        parsed = pd.to_datetime(non_null.head(30), errors="coerce")
        if parsed.notna().mean() >= 0.85 and (name_hint or parsed.notna().mean() >= 0.90):
            dt_cols.append(col)
    return dt_cols


def train_prediction_model(
    df,
    dataset_id,
    target_column,
    task_type,
    model_name,
    feature_columns=None,
    test_size=0.2,
):
    """
    Train, evaluate, explain, and persist a complete Scikit-Learn ML pipeline
    for regression or classification on any tabular dataset.
    """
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
        raise ValueError("Task type must be regression or classification.")
    if not 0 < test_size < 1:
        raise ValueError("test_size must be between 0 and 1.")
    if df.columns.duplicated().any():
        raise ValueError("Dataset has duplicate column names.")

    # ------------------------------------
    # 2. Select features and target
    # ------------------------------------
    auto_excluded_info: list[dict[str, str]] = []
    if feature_columns is None:
        auto_excluded_info = detect_excluded_leakage_columns(df, target_column)
        excluded_names = {item["column"] for item in auto_excluded_info}
        feature_columns = [
            column for column in df.columns
            if column != target_column and str(column) not in excluded_names
        ]
        # Fallback: if all columns were excluded, keep non-target columns
        if not feature_columns:
            feature_columns = [c for c in df.columns if c != target_column]
            auto_excluded_info = []
    else:
        if not feature_columns:
            raise ValueError("At least one feature is required.")
        if len(feature_columns) != len(set(feature_columns)):
            raise ValueError("Duplicate feature names are not allowed.")
        invalid_columns = [c for c in feature_columns if c not in df.columns]
        if invalid_columns:
            raise ValueError(f"Unknown feature columns: {invalid_columns}")
        if target_column in feature_columns:
            raise ValueError("Target column cannot also be a feature.")

    if not feature_columns:
        raise ValueError("No feature columns available.")

    working_df = df[feature_columns + [target_column]].copy()
    working_df = working_df.dropna(subset=[target_column])

    # ------------------------------------
    # 3. Validate target
    # ------------------------------------
    if task_type == "regression":
        working_df[target_column] = pd.to_numeric(
            working_df[target_column], errors="coerce"
        )
        working_df = working_df.dropna(subset=[target_column])

    if len(working_df) < 10:
        raise ValueError(
            "At least 10 valid records are required for model training."
        )

    if working_df[target_column].nunique() < 2:
        raise ValueError("Target must contain at least two unique values.")

    X = working_df[feature_columns]
    y = working_df[target_column]

    # ------------------------------------
    # 4. Remove entirely empty features
    # ------------------------------------
    non_empty_features = [c for c in X.columns if X[c].notna().any()]
    if not non_empty_features:
        raise ValueError("All selected features are empty.")
    X = X[non_empty_features]

    # ------------------------------------
    # 5. Identify numerical, datetime, and categorical features
    # ------------------------------------
    datetime_columns = _detect_datetime_feature_columns(X)
    numerical_columns = [
        c for c in X.select_dtypes(include=["number"]).columns.tolist()
        if c not in datetime_columns
    ]
    categorical_columns = [
        c for c in X.select_dtypes(include=["object", "category", "bool", "string"]).columns.tolist()
        if c not in datetime_columns
    ]

    if not numerical_columns and not categorical_columns and not datetime_columns:
        raise ValueError("No supported numerical, categorical, or date features found.")

    # ------------------------------------
    # 6. Build preprocessing pipelines (dense output for HistGradientBoosting compatibility)
    # ------------------------------------
    transformers = []

    if numerical_columns:
        numerical_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]
        )
        transformers.append(("numerical", numerical_pipeline, numerical_columns))

    if datetime_columns:
        datetime_pipeline = Pipeline(
            steps=[
                ("date_extract", DateFeatureExtractor()),
                ("imputer", SimpleImputer(strategy="median")),
                ("scaler", StandardScaler()),
            ]
        )
        transformers.append(("datetime", datetime_pipeline, datetime_columns))

    if categorical_columns:
        categorical_pipeline = Pipeline(
            steps=[
                ("imputer", SimpleImputer(strategy="most_frequent")),
                ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False, max_categories=25)),
            ]
        )
        transformers.append(("categorical", categorical_pipeline, categorical_columns))

    preprocessor = ColumnTransformer(transformers=transformers)

    # ------------------------------------
    # 7. Select model & handle small-sample KNN edge cases
    # ------------------------------------
    if task_type == "regression":
        if model_name not in REGRESSION_MODELS:
            raise ValueError(f"Unsupported regression model: {model_name}")
        model = clone(REGRESSION_MODELS[model_name])
    else:
        if model_name not in CLASSIFICATION_MODELS:
            raise ValueError(f"Unsupported classification model: {model_name}")
        model = clone(CLASSIFICATION_MODELS[model_name])

    # ------------------------------------
    # 8. Train-test split (stratified for classification when valid)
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
        X, y, test_size=test_size, random_state=42, stratify=stratify_values
    )

    # Ensure KNN n_neighbors never exceeds available training samples
    if model_name in {"knn_regressor", "knn_classifier"}:
        n_nb = max(1, min(5, len(X_train)))
        model.set_params(n_neighbors=n_nb)

    # ------------------------------------
    # 9. Fit pipeline & generate predictions
    # ------------------------------------
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("model", model),
        ]
    )
    pipeline.fit(X_train, y_train)
    predictions = pipeline.predict(X_test)
    train_predictions = pipeline.predict(X_train)

    # ------------------------------------
    # 10. Evaluate model (Test + Train + Cross-Validation)
    # ------------------------------------
    cv_score_mean = None
    if len(working_df) >= 25:
        try:
            scoring_key = "r2" if task_type == "regression" else "f1_weighted"
            n_folds = 5 if len(working_df) >= 60 else 3
            if task_type == "classification" and y.value_counts().min() < n_folds:
                n_folds = max(2, int(y.value_counts().min()))
            if n_folds >= 2:
                cv_scores = cross_val_score(pipeline, X, y, cv=n_folds, scoring=scoring_key)
                cv_score_mean = round(float(np.mean(cv_scores)), 4)
        except Exception:
            cv_score_mean = None

    if task_type == "regression":
        rmse = np.sqrt(mean_squared_error(y_test, predictions))
        train_r2 = round(float(r2_score(y_train, train_predictions)), 4)
        metrics = {
            "mae": round(float(mean_absolute_error(y_test, predictions)), 4),
            "rmse": round(float(rmse), 4),
            "r2_score": round(float(r2_score(y_test, predictions)), 4),
            "train_r2_score": train_r2,
            "cv_r2_score": cv_score_mean,
        }
        sample_predictions = [
            {
                "actual": round(float(act), 3),
                "predicted": round(float(pred), 3),
                "error": round(float(act - pred), 3),
            }
            for act, pred in list(zip(y_test.iloc[:15], predictions[:15]))
        ]
    else:
        metrics = {
            "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
            "precision_weighted": round(
                float(precision_score(y_test, predictions, average="weighted", zero_division=0)), 4
            ),
            "recall_weighted": round(
                float(recall_score(y_test, predictions, average="weighted", zero_division=0)), 4
            ),
            "f1_weighted": round(
                float(f1_score(y_test, predictions, average="weighted", zero_division=0)), 4
            ),
            "train_accuracy": round(float(accuracy_score(y_train, train_predictions)), 4),
            "cv_f1_score": cv_score_mean,
            "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
            "classification_report": classification_report(
                y_test, predictions, output_dict=True, zero_division=0
            ),
        }
        sample_predictions = [
            {
                "actual": str(act),
                "predicted": str(pred),
                "correct": str(act) == str(pred),
            }
            for act, pred in list(zip(y_test.iloc[:15], predictions[:15]))
        ]

    # ------------------------------------
    # 11. Save trained model pipeline
    # ------------------------------------
    dataset_model_dir = MODEL_DIR / str(dataset_id)
    dataset_model_dir.mkdir(parents=True, exist_ok=True)
    model_path = dataset_model_dir / f"{model_name}.joblib"

    joblib.dump(
        {
            "pipeline": pipeline,
            "target_column": target_column,
            "feature_columns": non_empty_features,
            "task_type": task_type,
            "model_name": model_name,
        },
        model_path,
    )

    return {
        "dataset_id": str(dataset_id),
        "target_column": target_column,
        "task_type": task_type,
        "model_name": model_name,
        "training_rows": len(X_train),
        "testing_rows": len(X_test),
        "feature_columns": non_empty_features,
        "excluded_columns": auto_excluded_info,
        "metrics": metrics,
        "sample_predictions": sample_predictions,
        "model_path": str(model_path),
    }
