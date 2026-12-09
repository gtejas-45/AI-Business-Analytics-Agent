
import pandas as pd


def suggest_task_type(df, target_column):

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if target_column not in df.columns:
        raise ValueError(
            f"Target column '{target_column}' does not exist."
        )

    target = df[target_column].dropna()

    if target.empty:
        raise ValueError(
            "Selected target column contains no valid values."
        )

    unique_count = target.nunique()

    if unique_count < 2:
        raise ValueError(
            "Target column must contain at least two unique values."
        )

    if pd.api.types.is_numeric_dtype(target):

        # This is a suggestion, not a final decision.
        if unique_count <= 20:
            suggested_task = "classification"
            reason = (
                "The numerical target has 20 or fewer "
                "unique values. It may represent class labels."
            )

        else:
            suggested_task = "regression"
            reason = (
                "The numerical target has more than 20 "
                "unique values. It may represent a continuous value."
            )

    else:

        suggested_task = "classification"

        reason = (
            "The target contains categorical values."
        )

    return {
        "target_column": target_column,
        "suggested_task_type": suggested_task,
        "unique_values": int(unique_count),
        "data_type": str(target.dtype),
        "reason": reason,
        "requires_user_confirmation": True
    }
