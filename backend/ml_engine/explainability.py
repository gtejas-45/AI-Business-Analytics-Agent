
import pandas as pd

from sklearn.inspection import permutation_importance


def explain_model(
    pipeline,
    X_test,
    y_test,
    n_repeats=10,
    scoring=None,
    top_n=10
):
    """
    Explain a trained ML pipeline using permutation importance.

    Parameters:
        pipeline: Trained Scikit-learn pipeline.
        X_test: Original, unprocessed test features.
        y_test: Actual test target values.
        n_repeats: Number of feature shuffling repetitions.
        scoring: Optional scoring metric.
        top_n: Number of important features to return.
    """

    # 1. Validate input
    if X_test is None or y_test is None:
        raise ValueError("Test features and target are required.")

    if not isinstance(X_test, pd.DataFrame):
        raise TypeError("X_test must be a Pandas DataFrame.")

    if X_test.empty:
        raise ValueError("Test dataset is empty.")

    if len(X_test) != len(y_test):
        raise ValueError(
            "X_test and y_test must have the same number of rows."
        )

    if n_repeats < 1:
        raise ValueError("n_repeats must be at least 1.")

    if top_n < 1:
        raise ValueError("top_n must be at least 1.")

    # 2. Calculate permutation importance
    result = permutation_importance(
        estimator=pipeline,
        X=X_test,
        y=y_test,
        n_repeats=n_repeats,
        random_state=42,
        scoring=scoring,
        n_jobs=-1
    )

    # 3. Create feature importance DataFrame
    importance_df = pd.DataFrame({

        "feature": X_test.columns,

        "importance_mean": result.importances_mean,

        "importance_std": result.importances_std

    })

    # 4. Sort by average importance
    importance_df = importance_df.sort_values(
        by="importance_mean",
        ascending=False
    ).reset_index(drop=True)

    # 5. Assign ranks
    importance_df["rank"] = (
        importance_df["importance_mean"]
        .rank(ascending=False, method="min")
        .astype(int)
    )

    # 6. Select top features
    top_features = importance_df.head(top_n)

    # 7. Prepare summary
    summary = {

        "total_features": int(len(importance_df)),

        "top_features": top_features[
            "feature"
        ].tolist(),

        "most_important_feature": (
            str(importance_df.iloc[0]["feature"])
        ),

        "importance_method": "Permutation Importance",

        "n_repeats": n_repeats

    }

    return {
        "summary": summary,
        "feature_importance": importance_df
    }
