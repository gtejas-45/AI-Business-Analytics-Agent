
import json
import pandas as pd
import numpy as np

from langchain_core.tools import StructuredTool


def convert_to_json(data):
    """Convert Python and Pandas values into JSON-safe text."""
    return json.dumps(data, default=str, indent=2)


def validate_dataframe(df):
    """Validate the dataset before running a tool."""

    if not isinstance(df, pd.DataFrame):
        raise ValueError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("The dataset is empty.")

    return True


def get_dataset_overview(df):
    """Return dataset dimensions, column names and data types."""

    validate_dataframe(df)

    result = {
        "total_rows": int(df.shape[0]),
        "total_columns": int(df.shape[1]),
        "columns": [str(col) for col in df.columns],
        "data_types": {
            str(col): str(dtype)
            for col, dtype in df.dtypes.items()
        },
        "memory_usage_bytes": int(
            df.memory_usage(deep=True).sum()
        )
    }

    return convert_to_json(result)


def get_column_summary(df, column_name: str):
    """Calculate statistics for a selected column."""

    validate_dataframe(df)

    if column_name not in df.columns:
        return convert_to_json({
            "error": f"Column '{column_name}' was not found.",
            "available_columns": [str(c) for c in df.columns]
        })

    series = df[column_name]

    result = {
        "column": str(column_name),
        "data_type": str(series.dtype),
        "total_values": int(series.count()),
        "missing_values": int(series.isna().sum()),
        "unique_values": int(series.nunique())
    }

    if pd.api.types.is_numeric_dtype(series):
        result["statistics"] = {
            "mean": float(series.mean()) if series.notna().any() else None,
            "median": float(series.median()) if series.notna().any() else None,
            "minimum": float(series.min()) if series.notna().any() else None,
            "maximum": float(series.max()) if series.notna().any() else None,
            "standard_deviation": (
                float(series.std()) if series.notna().any() else None
            )
        }

    else:
        result["top_values"] = (
            series.dropna()
            .astype(str)
            .value_counts()
            .head(10)
            .to_dict()
        )

    return convert_to_json(result)


def get_group_metrics(
    df,
    group_column: str,
    metric_column: str,
    aggregation: str = "sum"
):
    """Calculate a metric grouped by another column."""

    validate_dataframe(df)

    if group_column not in df.columns:
        return convert_to_json({
            "error": f"Group column '{group_column}' was not found."
        })

    if metric_column not in df.columns:
        return convert_to_json({
            "error": f"Metric column '{metric_column}' was not found."
        })

    allowed = ["sum", "mean", "count", "median"]

    if aggregation not in allowed:
        return convert_to_json({
            "error": "Unsupported aggregation.",
            "allowed_aggregations": allowed
        })

    if aggregation != "count" and not pd.api.types.is_numeric_dtype(
        df[metric_column]
    ):
        return convert_to_json({
            "error": "The selected metric column must be numeric for this aggregation."
        })

    grouped = df.groupby(
        group_column,
        dropna=False
    )[metric_column]

    if aggregation == "sum":
        output = grouped.sum()

    elif aggregation == "mean":
        output = grouped.mean()

    elif aggregation == "median":
        output = grouped.median()

    else:
        output = grouped.count()

    result = {
        "group_column": group_column,
        "metric_column": metric_column,
        "aggregation": aggregation,
        "results": [
            {
                "group": str(index),
                "value": float(value) if pd.notna(value) else None
            }
            for index, value in output.items()
        ]
    }

    return convert_to_json(result)


def get_top_categories(
    df,
    group_column: str,
    metric_column: str,
    top_n: int = 5,
    order: str = "highest"
):
    """Find the highest or lowest groups by a numeric metric."""

    validate_dataframe(df)

    if group_column not in df.columns:
        return convert_to_json({
            "error": f"Group column '{group_column}' was not found."
        })

    if metric_column not in df.columns:
        return convert_to_json({
            "error": f"Metric column '{metric_column}' was not found."
        })

    if not pd.api.types.is_numeric_dtype(df[metric_column]):
        return convert_to_json({
            "error": "Metric column must be numeric."
        })

    if order not in ["highest", "lowest"]:
        return convert_to_json({
            "error": "Order must be highest or lowest."
        })

    if not isinstance(top_n, int) or not 1 <= top_n <= 20:
        return convert_to_json({
            "error": "top_n must be an integer between 1 and 20."
        })

    grouped = (
        df.groupby(group_column, dropna=False)[metric_column]
        .sum()
        .sort_values(ascending=(order == "lowest"))
        .head(top_n)
    )

    result = {
        "group_column": group_column,
        "metric_column": metric_column,
        "order": order,
        "results": [
            {
                "group": str(index),
                "value": float(value) if pd.notna(value) else None
            }
            for index, value in grouped.items()
        ]
    }

    return convert_to_json(result)


def find_correlations(df, threshold: float = 0.5):
    """Find numeric column pairs with strong correlation."""

    validate_dataframe(df)

    if not isinstance(threshold, (int, float)) or not 0 <= threshold <= 1:
        return convert_to_json({
            "error": "Threshold must be between 0 and 1."
        })

    numeric_df = df.select_dtypes(include=np.number)

    if numeric_df.shape[1] < 2:
        return convert_to_json({
            "message": "At least two numeric columns are required."
        })

    correlation_matrix = numeric_df.corr()

    results = []

    for i in range(len(correlation_matrix.columns)):
        for j in range(i + 1, len(correlation_matrix.columns)):

            col1 = correlation_matrix.columns[i]
            col2 = correlation_matrix.columns[j]

            value = correlation_matrix.iloc[i, j]

            if pd.notna(value) and abs(value) >= threshold:
                results.append({
                    "column_1": str(col1),
                    "column_2": str(col2),
                    "correlation": float(value)
                })

    return convert_to_json({
        "threshold": threshold,
        "correlations": results,
        "warning": "Correlation does not establish causation."
    })


def get_missing_value_report(df):
    """Return missing-value counts and percentages for all columns."""

    validate_dataframe(df)

    results = []

    for column in df.columns:

        missing_count = int(df[column].isna().sum())

        results.append({
            "column": str(column),
            "missing_count": missing_count,
            "missing_percentage": round(
                (missing_count / len(df)) * 100, 2
            )
        })

    return convert_to_json({
        "total_rows": int(len(df)),
        "missing_values": results
    })



def create_business_tools(df):
    """Create typed tools bound to the supplied dataset."""

    validate_dataframe(df)

    def dataset_overview():
        return get_dataset_overview(df)

    def column_summary(column_name: str):
        return get_column_summary(df, column_name)

    def group_metrics(
        group_column: str,
        metric_column: str,
        aggregation: str = "sum"
    ):
        return get_group_metrics(
            df, group_column, metric_column, aggregation
        )

    def top_categories(
        group_column: str,
        metric_column: str,
        top_n: int = 5,
        order: str = "highest"
    ):
        return get_top_categories(
            df, group_column, metric_column, top_n, order
        )

    def correlations(threshold: float = 0.5):
        return find_correlations(df, threshold)

    def missing_value_report():
        return get_missing_value_report(df)

    tools = [
        StructuredTool.from_function(
            func=dataset_overview,
            name="get_dataset_overview",
            description=(
                "Get dataset dimensions, column names and data types."
            )
        ),
        StructuredTool.from_function(
            func=column_summary,
            name="get_column_summary",
            description=(
                "Analyze a column. Supply its exact column_name."
            )
        ),
        StructuredTool.from_function(
            func=group_metrics,
            name="get_group_metrics",
            description=(
                "Calculate sum, mean, count or median for a metric "
                "grouped by another column."
            )
        ),
        StructuredTool.from_function(
            func=top_categories,
            name="get_top_categories",
            description=(
                "Find the highest or lowest groups by a numeric metric."
            )
        ),
        StructuredTool.from_function(
            func=correlations,
            name="find_correlations",
            description=(
                "Find correlations between numeric columns."
            )
        ),
        StructuredTool.from_function(
            func=missing_value_report,
            name="get_missing_value_report",
            description=(
                "Report missing values and percentages for every column."
            )
        )
    ]

    return tools

