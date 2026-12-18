"""
Advanced ML Utilities:
- Target & Feature Correlation / Mutual-Information Readiness Analysis
- Multi-Model Benchmarking across all Regression & Classification algorithms
- Single-Record Real-Time Inference from saved `.joblib` pipelines
- Time-Series Trend + Seasonality Forecasting
- K-Means Customer/Record Segmentation
"""

import joblib
import numpy as np
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.feature_selection import mutual_info_classif, mutual_info_regression
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, silhouette_score
from sklearn.preprocessing import OrdinalEncoder, StandardScaler

from backend.ml_engine.trainer import (
    CLASSIFICATION_MODELS,
    MODEL_CATALOG,
    MODEL_DIR,
    REGRESSION_MODELS,
    detect_excluded_leakage_columns,
    train_prediction_model,
)


def analyze_target_correlations(
    df: pd.DataFrame,
    target_column: str,
    task_type: str = "regression",
) -> dict:
    """
    Compute feature-to-target correlation & mutual-information signal,
    feature-to-feature collinearity pairs, and recommended vs excluded features
    BEFORE training so users understand how ML models will learn from the data.
    """
    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' does not exist.")

    working = df.dropna(subset=[target_column]).copy()
    if len(working) < 5:
        raise ValueError("Not enough valid rows to analyze correlations.")

    excluded = detect_excluded_leakage_columns(working, target_column)
    excluded_names = {item["column"] for item in excluded}

    # Prepare numeric target vector
    if task_type == "regression":
        y_num = pd.to_numeric(working[target_column], errors="coerce")
        valid_mask = y_num.notna()
        working = working[valid_mask]
        y_vec = y_num[valid_mask].values
    else:
        y_codes, _ = pd.factorize(working[target_column].astype(str))
        y_vec = y_codes.astype(float)

    feature_signals = []
    candidate_cols = [c for c in working.columns if c != target_column]

    # Build numeric encodings for mutual information across mixed features
    encoded_cols = {}
    for col in candidate_cols:
        s = working[col]
        if not s.notna().any():
            continue
        if pd.api.types.is_numeric_dtype(s):
            filled = s.fillna(s.median()).astype(float)
            encoded_cols[str(col)] = filled.values
        else:
            codes, _ = pd.factorize(s.fillna("Unknown").astype(str))
            encoded_cols[str(col)] = codes.astype(float)

    mi_scores_map = {}
    if encoded_cols and len(working) >= 10:
        X_enc = np.column_stack(list(encoded_cols.values()))
        try:
            if task_type == "regression":
                mi = mutual_info_regression(X_enc, y_vec, random_state=42)
            else:
                mi = mutual_info_classif(X_enc, y_vec.astype(int), random_state=42)
            max_mi = max(float(np.max(mi)), 1e-6)
            for col_name, score in zip(encoded_cols.keys(), mi):
                mi_scores_map[col_name] = round(float(score / max_mi), 3)
        except Exception:
            pass

    for col in candidate_cols:
        col_str = str(col)
        s = working[col]
        is_num = pd.api.types.is_numeric_dtype(s)
        pearson_r = None
        if is_num and s.nunique(dropna=True) > 1 and np.std(y_vec) > 0:
            aligned = pd.DataFrame({"x": pd.to_numeric(s, errors="coerce"), "y": y_vec}).dropna()
            if len(aligned) >= 3 and aligned["x"].std() > 0:
                pearson_r = round(float(aligned["x"].corr(aligned["y"])), 4)

        signal_score = abs(pearson_r) if pearson_r is not None else mi_scores_map.get(col_str, 0.0)
        strength = "Strong" if signal_score >= 0.6 else ("Moderate" if signal_score >= 0.3 else "Weak")
        direction = (
            "Positive" if (pearson_r is not None and pearson_r >= 0)
            else ("Negative" if pearson_r is not None else "Non-linear / Categorical")
        )

        feature_signals.append({
            "feature": col_str,
            "data_type": "Numeric" if is_num else "Categorical / Date",
            "pearson_correlation": pearson_r,
            "mutual_info_score": mi_scores_map.get(col_str, 0.0),
            "signal_score": round(float(signal_score), 3),
            "strength": strength,
            "direction": direction,
            "missing_count": int(df[col].isna().sum()),
            "auto_excluded": col_str in excluded_names,
        })

    feature_signals.sort(key=lambda item: item["signal_score"], reverse=True)

    # Identify strong feature-to-feature collinearity pairs
    num_df = working.select_dtypes(include="number").drop(columns=[target_column], errors="ignore")
    collinearity_pairs = []
    if num_df.shape[1] >= 2:
        corr_mat = num_df.corr()
        cols = list(corr_mat.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                val = corr_mat.iloc[i, j]
                if pd.notna(val) and abs(val) >= 0.70:
                    collinearity_pairs.append({
                        "feature_1": str(cols[i]),
                        "feature_2": str(cols[j]),
                        "correlation": round(float(val), 3),
                    })
        collinearity_pairs.sort(key=lambda x: abs(x["correlation"]), reverse=True)

    recommended_features = [
        item["feature"] for item in feature_signals if not item["auto_excluded"]
    ]

    return {
        "target_column": target_column,
        "task_type": task_type,
        "valid_rows": int(len(working)),
        "feature_correlations": feature_signals,
        "collinearity_pairs": collinearity_pairs[:10],
        "recommended_features": recommended_features,
        "excluded_columns": excluded,
        "model_catalog": MODEL_CATALOG.get(task_type, []),
    }


def compare_prediction_models(
    df: pd.DataFrame,
    dataset_id: str,
    target_column: str,
    task_type: str,
    feature_columns: list[str] | None = None,
    test_size: float = 0.2,
    candidate_models: list[str] | None = None,
) -> dict:
    """
    Train and benchmark all supported Regression or Classification algorithms
    and automatically rank them by R² (regression) or Weighted F1 (classification).
    """
    if task_type == "regression":
        all_candidates = list(REGRESSION_MODELS.keys())
        primary_metric = "r2_score"
    elif task_type == "classification":
        all_candidates = list(CLASSIFICATION_MODELS.keys())
        primary_metric = "f1_weighted"
    else:
        raise ValueError("Task type must be 'regression' or 'classification'.")

    selected_candidates = [
        m for m in (candidate_models or all_candidates) if m in all_candidates
    ] or all_candidates

    catalog_lookup = {
        item["value"]: item
        for item in MODEL_CATALOG.get(task_type, [])
    }

    comparison = []
    failed_models = []
    best_result = None
    best_score = float("-inf")

    for model_name in selected_candidates:
        try:
            result = train_prediction_model(
                df=df,
                dataset_id=dataset_id,
                target_column=target_column,
                task_type=task_type,
                model_name=model_name,
                feature_columns=feature_columns,
                test_size=test_size,
            )
            metrics = result["metrics"]
            score = float(metrics.get(primary_metric, 0.0))
            info = catalog_lookup.get(model_name, {})

            comparison.append(
                {
                    "model_name": model_name,
                    "label": info.get("label", model_name.replace("_", " ").title()),
                    "family": info.get("family", "ML Model"),
                    "most_used": bool(info.get("most_used", False)),
                    "metrics": metrics,
                    "primary_metric": primary_metric,
                    "primary_score": score,
                    "training_rows": result["training_rows"],
                    "testing_rows": result["testing_rows"],
                    "model_path": result["model_path"],
                }
            )

            if score > best_score:
                best_score = score
                best_result = result
        except Exception as err:
            failed_models.append({"model_name": model_name, "error": str(err)})

    if not comparison:
        raise ValueError(
            "All candidate models failed to train: "
            + "; ".join(f"{f['model_name']}: {f['error']}" for f in failed_models[:3])
        )

    comparison.sort(key=lambda item: item["primary_score"], reverse=True)

    return {
        "best_model_name": best_result["model_name"] if best_result else None,
        "primary_metric": primary_metric,
        "best_result": best_result,
        "comparison": comparison,
        "failed_models": failed_models,
    }


def predict_single_record(
    dataset_id: str,
    model_name: str,
    input_data: dict,
) -> dict:
    """Run real-time single-record prediction using a saved `.joblib` pipeline."""
    if not isinstance(input_data, dict) or not input_data:
        raise ValueError("Input feature values are required.")

    model_path = (MODEL_DIR / str(dataset_id) / f"{model_name}.joblib").resolve()
    base_dir = (MODEL_DIR / str(dataset_id)).resolve()

    if model_path.parent != base_dir or not model_path.is_file():
        raise FileNotFoundError(
            f"Trained model '{model_name}' not found for this dataset. Train the model first."
        )

    saved = joblib.load(model_path)
    pipeline = saved["pipeline"]
    feature_columns = saved["feature_columns"]
    task_type = saved["task_type"]
    target_column = saved["target_column"]

    row = {}
    for col in feature_columns:
        val = input_data.get(col)
        row[col] = None if val == "" else val

    input_df = pd.DataFrame([row], columns=feature_columns)

    prediction = pipeline.predict(input_df)[0]
    if isinstance(prediction, np.generic):
        prediction = prediction.item()

    probabilities = None
    if task_type == "classification" and hasattr(pipeline, "predict_proba"):
        try:
            probs = pipeline.predict_proba(input_df)[0]
            classes = getattr(pipeline, "classes_", None)
            if classes is not None:
                probabilities = [
                    {
                        "label": str(label.item() if isinstance(label, np.generic) else label),
                        "probability": round(float(prob), 4),
                    }
                    for label, prob in zip(classes, probs)
                ]
                probabilities.sort(key=lambda item: item["probability"], reverse=True)
        except Exception:
            probabilities = None

    return {
        "dataset_id": str(dataset_id),
        "model_name": model_name,
        "target_column": target_column,
        "task_type": task_type,
        "prediction": prediction,
        "probabilities": probabilities,
        "input_used": row,
    }


def forecast_metric(
    df: pd.DataFrame,
    date_column: str,
    metric_column: str,
    periods: int = 6,
    frequency: str = "MS",
) -> dict:
    """Forecast future metric values using linear trend + cyclic monthly seasonality."""
    if date_column not in df.columns:
        raise ValueError(f"Date column '{date_column}' does not exist.")
    if metric_column not in df.columns:
        raise ValueError(f"Metric column '{metric_column}' does not exist.")
    if not 1 <= periods <= 24:
        raise ValueError("Forecast periods must be between 1 and 24.")

    working = df[[date_column, metric_column]].copy()
    working[date_column] = pd.to_datetime(working[date_column], errors="coerce")
    working[metric_column] = pd.to_numeric(working[metric_column], errors="coerce")
    working = working.dropna(subset=[date_column, metric_column])

    if working.empty:
        raise ValueError("No valid date and metric pairs found for forecasting.")

    series_df = (
        working.set_index(date_column)[metric_column]
        .resample(frequency)
        .sum()
        .reset_index()
        .sort_values(date_column)
        .reset_index(drop=True)
    )

    if len(series_df) < 4:
        raise ValueError("At least 4 time periods are required to build a reliable forecast.")

    series_df["t"] = np.arange(len(series_df), dtype=float)
    months = series_df[date_column].dt.month.astype(float)
    series_df["sin_m"] = np.sin(2 * np.pi * months / 12.0)
    series_df["cos_m"] = np.cos(2 * np.pi * months / 12.0)

    feature_cols = ["t", "sin_m", "cos_m"] if len(series_df) >= 8 else ["t"]
    X = series_df[feature_cols].values
    y = series_df[metric_column].values

    model = LinearRegression()
    model.fit(X, y)
    fitted = model.predict(X)

    mae = round(float(mean_absolute_error(y, fitted)), 2)
    r2 = round(float(r2_score(y, fitted)), 4)

    last_date = series_df[date_column].iloc[-1]
    future_dates = pd.date_range(start=last_date, periods=periods + 1, freq=frequency)[1:]

    future_t = np.arange(len(series_df), len(series_df) + periods, dtype=float)
    future_df = pd.DataFrame({"t": future_t})
    future_months = pd.Series(future_dates).dt.month.astype(float).values
    future_df["sin_m"] = np.sin(2 * np.pi * future_months / 12.0)
    future_df["cos_m"] = np.cos(2 * np.pi * future_months / 12.0)

    forecast_values = model.predict(future_df[feature_cols].values)

    historical = [
        {
            "period": row[date_column].strftime("%Y-%m-%d"),
            "actual": round(float(row[metric_column]), 2),
            "fitted": round(float(fitted[idx]), 2),
        }
        for idx, row in series_df.iterrows()
    ]

    forecast = [
        {
            "period": dt.strftime("%Y-%m-%d"),
            "predicted": round(float(val), 2),
        }
        for dt, val in zip(future_dates, forecast_values)
    ]

    avg_hist = float(np.mean(y))
    avg_forecast = float(np.mean(forecast_values))
    change_pct = round(((avg_forecast - avg_hist) / avg_hist) * 100, 2) if avg_hist else 0.0

    return {
        "date_column": date_column,
        "metric_column": metric_column,
        "frequency": frequency,
        "periods": periods,
        "metrics": {
            "mae": mae,
            "r2_score": r2,
            "historical_average": round(avg_hist, 2),
            "forecast_average": round(avg_forecast, 2),
            "projected_change_percent": change_pct,
            "trend_direction": "upward" if change_pct > 1 else ("downward" if change_pct < -1 else "stable"),
        },
        "historical": historical,
        "forecast": forecast,
    }


def segment_records(
    df: pd.DataFrame,
    feature_columns: list[str] | None = None,
    n_clusters: int = 3,
) -> dict:
    """Segment records using K-Means clustering on standardized numeric features."""
    if not 2 <= n_clusters <= 8:
        raise ValueError("Number of clusters must be between 2 and 8.")

    if feature_columns:
        missing = [c for c in feature_columns if c not in df.columns]
        if missing:
            raise ValueError(f"Unknown feature columns: {missing}")
        selected = feature_columns
    else:
        selected = df.select_dtypes(include="number").columns.tolist()

    numeric_cols = [
        col for col in selected
        if pd.api.types.is_numeric_dtype(df[col]) and df[col].notna().any()
    ]

    if len(numeric_cols) < 2:
        raise ValueError("At least 2 numeric columns are required for segmentation.")

    X = df[numeric_cols].copy()
    if len(X) < n_clusters * 3:
        raise ValueError(f"At least {n_clusters * 3} rows are required for {n_clusters} clusters.")

    imputer = SimpleImputer(strategy="median")
    scaler = StandardScaler()
    X_imputed = imputer.fit_transform(X)
    X_scaled = scaler.fit_transform(X_imputed)

    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = kmeans.fit_predict(X_scaled)

    sil_score = None
    if len(X) > n_clusters:
        try:
            sil_score = round(float(silhouette_score(X_scaled, labels)), 4)
        except Exception:
            sil_score = None

    clustered_df = pd.DataFrame(X_imputed, columns=numeric_cols)
    clustered_df["cluster"] = labels

    total_rows = len(clustered_df)
    global_means = clustered_df[numeric_cols].mean()

    segments = []
    for cluster_id in range(n_clusters):
        subset = clustered_df[clustered_df["cluster"] == cluster_id]
        means = subset[numeric_cols].mean()

        rel_diff = ((means - global_means) / (global_means.abs() + 1e-9)).abs()
        top_feature = str(rel_diff.idxmax())
        direction = "High" if means[top_feature] >= global_means[top_feature] else "Low"

        segments.append(
            {
                "cluster_id": int(cluster_id),
                "label": f"Segment {cluster_id + 1} ({direction} {top_feature})",
                "record_count": int(len(subset)),
                "share_percent": round((len(subset) / total_rows) * 100, 2),
                "feature_averages": {
                    col: round(float(means[col]), 2) for col in numeric_cols
                },
            }
        )

    segments.sort(key=lambda item: item["record_count"], reverse=True)

    return {
        "n_clusters": n_clusters,
        "total_records": int(total_rows),
        "feature_columns": numeric_cols,
        "silhouette_score": sil_score,
        "segments": segments,
    }
