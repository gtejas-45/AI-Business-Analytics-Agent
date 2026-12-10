
import pandas as pd

from sklearn.ensemble import IsolationForest
from sklearn.impute import SimpleImputer


def detect_anomalies(
    df,
    feature_columns=None,
    contamination=0.05,
    n_estimators=100,
    random_state=42
):
    """
    Detect unusual records using Isolation Forest.

    This initial implementation uses numerical features.
    """

    # --------------------------------
    # 1. Validate dataset
    # --------------------------------

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if df.columns.duplicated().any():
        raise ValueError("Duplicate column names are not allowed.")

    if not 0 < contamination <= 0.5:
        raise ValueError(
            "contamination must be greater than 0 and at most 0.5."
        )

    if n_estimators < 1:
        raise ValueError("n_estimators must be at least 1.")

    # --------------------------------
    # 2. Select features
    # --------------------------------

    if feature_columns is None:

        feature_columns = df.select_dtypes(
            include="number"
        ).columns.tolist()

    else:

        if not feature_columns:
            raise ValueError("At least one feature is required.")

        if len(feature_columns) != len(set(feature_columns)):
            raise ValueError("Duplicate feature names are not allowed.")

        missing_columns = [
            column
            for column in feature_columns
            if column not in df.columns
        ]

        if missing_columns:
            raise ValueError(
                f"Columns not found: {missing_columns}"
            )

    if not feature_columns:
        raise ValueError("No numerical features available.")

    # --------------------------------
    # 3. Keep numerical features only
    # --------------------------------

    X = df[feature_columns].copy()

    non_numeric_columns = X.select_dtypes(
        exclude="number"
    ).columns.tolist()

    if non_numeric_columns:
        raise ValueError(
            "Only numerical features are supported in this "
            f"version. Invalid columns: {non_numeric_columns}"
        )

    # Remove entirely empty columns
    valid_columns = [
        column
        for column in X.columns
        if X[column].notna().any()
    ]

    X = X[valid_columns]

    if X.empty or len(valid_columns) == 0:
        raise ValueError("No usable numerical features found.")

    # --------------------------------
    # 4. Check number of records
    # --------------------------------

    if len(X) < 10:
        raise ValueError(
            "At least 10 records are required for this workflow."
        )

    # --------------------------------
    # 5. Handle missing values
    # --------------------------------

    imputer = SimpleImputer(
        strategy="median"
    )

    X_processed = imputer.fit_transform(X)

    # --------------------------------
    # 6. Build Isolation Forest
    # --------------------------------

    model = IsolationForest(
        n_estimators=n_estimators,
        contamination=contamination,
        random_state=random_state,
        n_jobs=-1
    )

    # --------------------------------
    # 7. Train anomaly detector
    # --------------------------------

    model.fit(X_processed)

    # --------------------------------
    # 8. Identify anomalies
    # --------------------------------

    predictions = model.predict(X_processed)

    decision_scores = model.decision_function(
        X_processed
    )

    # Lower decision score = more unusual.
    # Negating it makes larger scores more unusual.
    anomaly_scores = -decision_scores

    # --------------------------------
    # 9. Create result DataFrame
    # --------------------------------

    results = df[valid_columns].copy()

    results.insert(
        0,
        "row_index",
        df.index
    )

    results["anomaly_score"] = anomaly_scores

    results["is_anomaly"] = (
        predictions == -1
    )

    results["anomaly_label"] = [
        "Anomaly" if value == -1 else "Normal"
        for value in predictions
    ]

    # Most unusual records first
    results = results.sort_values(
        by="anomaly_score",
        ascending=False
    ).reset_index(drop=True)

    # --------------------------------
    # 10. Generate summary
    # --------------------------------

    total_records = len(results)

    anomaly_count = int(
        (results["is_anomaly"]).sum()
    )

    normal_count = total_records - anomaly_count

    report = {

        "total_records": total_records,

        "anomaly_count": anomaly_count,

        "normal_count": normal_count,

        "anomaly_percentage": round(
            (anomaly_count / total_records) * 100,
            2
        ),

        "contamination_setting": contamination,

        "features_used": valid_columns,

        "algorithm": "Isolation Forest"

    }

    return report, results
