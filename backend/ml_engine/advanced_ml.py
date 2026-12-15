from pathlib import Path
import joblib
import numpy as np
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, silhouette_score
from sklearn.preprocessing import StandardScaler

# Import existing model lists, saved model folder, and training function from trainer.py
from backend.ml_engine.trainer import (
    CLASSIFICATION_MODELS,
    MODEL_DIR,
    REGRESSION_MODELS,
    train_prediction_model,
)


def compare_prediction_models(
    df: pd.DataFrame,
    dataset_id: str,
    target_column: str,
    task_type: str,
    feature_columns: list[str] | None = None,
    test_size: float = 0.2,
) -> dict:
    # Choose candidate algorithms and primary scoring metric based on task type
    if task_type == "regression":
        candidate_models = list(REGRESSION_MODELS.keys())
        primary_metric = "r2_score"
    elif task_type == "classification":
        candidate_models = list(CLASSIFICATION_MODELS.keys())
        primary_metric = "f1_weighted"
    else:
        raise ValueError("Task type must be 'regression' or 'classification'.")

    comparison = []
    best_result = None
    best_score = float("-inf")

    # Train each model using trainer.py and collect its test metrics
    for model_name in candidate_models:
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

        comparison.append(
            {
                "model_name": model_name,
                "metrics": metrics,
                "primary_metric": primary_metric,
                "primary_score": score,
                "training_rows": result["training_rows"],
                "testing_rows": result["testing_rows"],
                "model_path": result["model_path"],
            }
        )

        # Keep track of whichever model scored highest
        if score > best_score:
            best_score = score
            best_result = result

    # Sort models from highest score to lowest score for the comparison table
    comparison.sort(key=lambda item: item["primary_score"], reverse=True)

    return {
        "best_model_name": best_result["model_name"] if best_result else None,
        "primary_metric": primary_metric,
        "best_result": best_result,
        "comparison": comparison,
    }


def predict_single_record(
    dataset_id: str,
    model_name: str,
    input_data: dict,
) -> dict:
    # Make sure the user sent feature values to predict on
    if not isinstance(input_data, dict) or not input_data:
        raise ValueError("Input feature values are required.")

    # Build safe file path to the trained model saved in trained_models/<dataset_id>/
    model_path = (MODEL_DIR / str(dataset_id) / f"{model_name}.joblib").resolve()
    base_dir = (MODEL_DIR / str(dataset_id)).resolve()

    if model_path.parent != base_dir or not model_path.is_file():
        raise FileNotFoundError(
            f"Trained model '{model_name}' not found for this dataset. Train the model first."
        )

    # Load the saved Scikit-Learn pipeline and metadata from disk
    saved = joblib.load(model_path)
    pipeline = saved["pipeline"]
    feature_columns = saved["feature_columns"]
    task_type = saved["task_type"]
    target_column = saved["target_column"]

    # Match the exact feature order expected by the trained pipeline
    row = {}
    for col in feature_columns:
        val = input_data.get(col)
        row[col] = None if val == "" else val

    input_df = pd.DataFrame([row], columns=feature_columns)

    # Run prediction using the preprocessing + model pipeline
    prediction = pipeline.predict(input_df)[0]
    if isinstance(prediction, np.generic):
        prediction = prediction.item()

    # For classification models, also calculate class probability percentages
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
    # Validate columns and forecast length
    if date_column not in df.columns:
        raise ValueError(f"Date column '{date_column}' does not exist.")
    if metric_column not in df.columns:
        raise ValueError(f"Metric column '{metric_column}' does not exist.")
    if not 1 <= periods <= 24:
        raise ValueError("Forecast periods must be between 1 and 24.")

    # Convert date and metric columns cleanly and drop missing rows
    working = df[[date_column, metric_column]].copy()
    working[date_column] = pd.to_datetime(working[date_column], errors="coerce")
    working[metric_column] = pd.to_numeric(working[metric_column], errors="coerce")
    working = working.dropna(subset=[date_column, metric_column])

    if working.empty:
        raise ValueError("No valid date and metric pairs found for forecasting.")

    # Group metric totals by month (or chosen frequency) in chronological order
    series_df = (
        working.set_index(date_column)[metric_column]
        .resample(frequency)
        .sum()
        .reset_index()
        .sort_values(date_column)
        .reset_index(drop=True)
    )

    if len(series_df) < 4:
        raise ValueError(
            "At least 4 time periods are required to build a reliable forecast."
        )

    # Create time step index and cyclic month features for trend + seasonality
    series_df["t"] = np.arange(len(series_df), dtype=float)
    months = series_df[date_column].dt.month.astype(float)
    series_df["sin_m"] = np.sin(2 * np.pi * months / 12.0)
    series_df["cos_m"] = np.cos(2 * np.pi * months / 12.0)

    feature_cols = ["t", "sin_m", "cos_m"] if len(series_df) >= 8 else ["t"]
    X = series_df[feature_cols].values
    y = series_df[metric_column].values

    # Fit linear regression on historical periods and check error
    model = LinearRegression()
    model.fit(X, y)
    fitted = model.predict(X)

    mae = round(float(mean_absolute_error(y, fitted)), 2)
    r2 = round(float(r2_score(y, fitted)), 4)

    # Build future period dates starting after the latest date in dataset
    last_date = series_df[date_column].iloc[-1]
    future_dates = pd.date_range(
        start=last_date,
        periods=periods + 1,
        freq=frequency,
    )[1:]

    future_t = np.arange(len(series_df), len(series_df) + periods, dtype=float)
    future_df = pd.DataFrame({"t": future_t})
    future_months = pd.Series(future_dates).dt.month.astype(float).values
    future_df["sin_m"] = np.sin(2 * np.pi * future_months / 12.0)
    future_df["cos_m"] = np.cos(2 * np.pi * future_months / 12.0)

    # Predict values for the future periods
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

    # Compare historical mean vs forecast mean to summarize growth direction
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
    # Validate requested cluster count
    if not 2 <= n_clusters <= 8:
        raise ValueError("Number of clusters must be between 2 and 8.")

    # Use provided columns or pick all numeric columns automatically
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
        raise ValueError(
            f"At least {n_clusters * 3} rows are required for {n_clusters} clusters."
        )

    # Fill missing values with median and standardize features before K-Means
    imputer = SimpleImputer(strategy="median")
    scaler = StandardScaler()
    X_imputed = imputer.fit_transform(X)
    X_scaled = scaler.fit_transform(X_imputed)

    # Fit K-Means clustering and calculate cluster quality score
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

    # Build readable summary profile for each discovered segment
    segments = []
    for cluster_id in range(n_clusters):
        subset = clustered_df[clustered_df["cluster"] == cluster_id]
        means = subset[numeric_cols].mean()

        # Find which feature differs most from dataset average to name the segment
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

    # Show largest segments first
    segments.sort(key=lambda item: item["record_count"], reverse=True)

    return {
        "n_clusters": n_clusters,
        "total_records": int(total_rows),
        "feature_columns": numeric_cols,
        "silhouette_score": sil_score,
        "segments": segments,
    }
