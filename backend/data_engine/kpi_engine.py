
import re
from pathlib import Path

import pandas as pd
import numpy as np


# --------------------------------------------------
# STEP 1: VALIDATE INPUT DATA
# --------------------------------------------------

def validate_dataset(df):

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if len(df.columns) == 0:
        raise ValueError("Dataset has no columns.")

    if df.columns.duplicated().any():
        raise ValueError("Dataset contains duplicate column names.")


# --------------------------------------------------
# STEP 2: SUGGEST BUSINESS COLUMN MEANINGS
# --------------------------------------------------

def normalize_name(name):

    return re.sub(
        r"[^a-z0-9]+",
        "_",
        str(name).lower()
    ).strip("_")


def suggest_semantic_columns(df):
    """
    Suggest possible business meanings using column names.

    IMPORTANT:
    These are suggestions only.
    They must not be treated as confirmed business meanings.
    """

    aliases = {

        "sales": [
            "sales",
            "sale",
            "revenue",
            "total_revenue",
            "sales_amount"
        ],

        "profit": [
            "profit",
            "net_profit",
            "gross_profit"
        ],

        "cost": [
            "cost",
            "expense",
            "expenses",
            "total_cost"
        ],

        "salary": [
            "salary",
            "annual_salary",
            "monthly_salary",
            "employee_salary"
        ],

        "balance": [
            "balance",
            "account_balance",
            "current_balance"
        ],

        "transaction_amount": [
            "transaction_amount",
            "transaction_value",
            "payment_amount"
        ],

        "order_id": [
            "order_id",
            "order_number",
            "order_no"
        ],

        "employee_id": [
            "employee_id",
            "emp_id",
            "staff_id"
        ],

        "date": [
            "date",
            "order_date",
            "transaction_date",
            "created_at",
            "timestamp"
        ],

        "status": [
            "status",
            "employee_status",
            "attrition",
            "employment_status"
        ]
    }

    suggestions = {}

    normalized_columns = {
        column: normalize_name(column)
        for column in df.columns
    }

    for role, possible_names in aliases.items():

        candidates = []

        for column, normalized in normalized_columns.items():

            for alias in possible_names:

                if (
                    normalized == alias
                    or alias in normalized.split("_")
                    or normalized.startswith(alias + "_")
                ):

                    candidates.append(str(column))
                    break

        if candidates:
            suggestions[role] = candidates

    return suggestions


# --------------------------------------------------
# STEP 3: GENERAL NUMERICAL KPIs
# --------------------------------------------------

def calculate_general_kpis(df):

    numerical_columns = df.select_dtypes(
        include="number"
    ).columns.tolist()

    report = {

        "record_count": int(len(df)),

        "column_count": int(len(df.columns)),

        "numerical_metrics": {}

    }

    for column in numerical_columns:

        series = df[column].dropna()

        if series.empty:
            continue

        report["numerical_metrics"][column] = {

            "count": int(series.count()),

            "sum": round(float(series.sum()), 2),

            "mean": round(float(series.mean()), 2),

            "median": round(float(series.median()), 2),

            "minimum": round(float(series.min()), 2),

            "maximum": round(float(series.max()), 2),

            "standard_deviation": round(
                float(series.std()), 2
            )

        }

    # Unique value counts for every column.
    report["unique_counts"] = {
        str(column): int(df[column].nunique())
        for column in df.columns
    }

    return report


# --------------------------------------------------
# STEP 4: VALIDATE CONFIRMED SEMANTIC MAPPING
# --------------------------------------------------

def validate_semantic_mapping(df, semantic_mapping):

    if semantic_mapping is None:
        return {}

    if not isinstance(semantic_mapping, dict):
        raise TypeError(
            "semantic_mapping must be a dictionary."
        )

    allowed_roles = {
        "sales",
        "profit",
        "cost",
        "salary",
        "balance",
        "transaction_amount",
        "order_id",
        "employee_id",
        "date",
        "status"
    }

    for role, column in semantic_mapping.items():

        if role not in allowed_roles:
            raise ValueError(
                f"Unsupported semantic role: {role}"
            )

        if column not in df.columns:
            raise ValueError(
                f"Column '{column}' does not exist in the dataset."
            )

    return semantic_mapping


# --------------------------------------------------
# STEP 5: BUSINESS-SPECIFIC KPIs
# --------------------------------------------------

def calculate_business_kpis(df, semantic_mapping):

    mapping = validate_semantic_mapping(
        df,
        semantic_mapping
    )

    report = {}

    # Total sales
    if "sales" in mapping:

        sales_column = mapping["sales"]

        sales = pd.to_numeric(
            df[sales_column],
            errors="coerce"
        )

        report["total_sales"] = round(
            float(sales.sum()), 2
        )

    # Total profit
    if "profit" in mapping:

        profit_column = mapping["profit"]

        profit = pd.to_numeric(
            df[profit_column],
            errors="coerce"
        )

        report["total_profit"] = round(
            float(profit.sum()), 2
        )

    # Profit margin
    if (
        "sales" in mapping
        and "profit" in mapping
    ):

        sales = pd.to_numeric(
            df[mapping["sales"]],
            errors="coerce"
        )

        profit = pd.to_numeric(
            df[mapping["profit"]],
            errors="coerce"
        )

        total_sales = sales.sum()
        total_profit = profit.sum()

        if total_sales != 0:

            report["profit_margin_percentage"] = round(
                float((total_profit / total_sales) * 100),
                2
            )

        else:
            report["profit_margin_percentage"] = None

    # Average order value
    if (
        "sales" in mapping
        and "order_id" in mapping
    ):

        sales = pd.to_numeric(
            df[mapping["sales"]],
            errors="coerce"
        )

        unique_orders = df[
            mapping["order_id"]
        ].nunique()

        if unique_orders > 0:

            report["average_order_value"] = round(
                float(sales.sum() / unique_orders),
                2
            )

        else:
            report["average_order_value"] = None

    # Average salary
    if "salary" in mapping:

        salary = pd.to_numeric(
            df[mapping["salary"]],
            errors="coerce"
        )

        report["average_salary"] = (
            round(float(salary.mean()), 2)
            if salary.notna().any()
            else None
        )

    # Average account balance
    if "balance" in mapping:

        balance = pd.to_numeric(
            df[mapping["balance"]],
            errors="coerce"
        )

        report["average_balance"] = (
            round(float(balance.mean()), 2)
            if balance.notna().any()
            else None
        )

    # Transaction value
    if "transaction_amount" in mapping:

        amount = pd.to_numeric(
            df[mapping["transaction_amount"]],
            errors="coerce"
        )

        report["total_transaction_value"] = round(
            float(amount.sum()), 2
        )

        report["average_transaction_value"] = (
            round(float(amount.mean()), 2)
            if amount.notna().any()
            else None
        )

    return report


# --------------------------------------------------
# STEP 6: GROUP-WISE KPI ANALYSIS
# --------------------------------------------------

def calculate_grouped_metrics(
    df,
    group_columns,
    metric_columns,
    aggregation="sum"
):
    """
    Calculate metrics for each group.

    Example:
        Category-wise sales
        Department-wise average salary
    """

    if not group_columns:
        raise ValueError(
            "At least one grouping column is required."
        )

    if aggregation not in {"sum", "mean", "median", "count"}:
        raise ValueError("Unsupported aggregation method.")

    all_columns = group_columns + metric_columns

    for column in all_columns:

        if column not in df.columns:
            raise ValueError(
                f"Column '{column}' does not exist."
            )

    if aggregation != "count":

        for column in metric_columns:

            if not pd.api.types.is_numeric_dtype(df[column]):
                raise TypeError(
                    f"Column '{column}' must be numerical "
                    "for this aggregation."
                )

    grouped = df.groupby(
        group_columns,
        dropna=False
    )

    if aggregation == "count":

        result = grouped.size().reset_index(
            name="record_count"
        )

    else:

        result = getattr(grouped[metric_columns], aggregation)()
        result = result.reset_index()

    return result.to_dict(orient="records")


# --------------------------------------------------
# STEP 7: PERIOD-WISE COMPARISON
# --------------------------------------------------

def calculate_period_comparison(
    df,
    date_column,
    metric_column,
    aggregation="sum",
    frequency="MS"
):
    """
    Compare a numerical metric over time.

    MS = Month Start
    QS = Quarter Start
    YS = Year Start
    """

    if date_column not in df.columns:
        raise ValueError("Date column does not exist.")

    if metric_column not in df.columns:
        raise ValueError("Metric column does not exist.")

    if aggregation not in {"sum", "mean", "median"}:
        raise ValueError("Unsupported aggregation.")

    working_df = df[
        [date_column, metric_column]
    ].copy()

    working_df[date_column] = pd.to_datetime(
        working_df[date_column],
        errors="coerce"
    )

    working_df[metric_column] = pd.to_numeric(
        working_df[metric_column],
        errors="coerce"
    )

    working_df = working_df.dropna()

    if working_df.empty:
        return []

    period_data = (
        working_df
        .groupby(
            pd.Grouper(
                key=date_column,
                freq=frequency
            )
        )[metric_column]
        .agg(aggregation)
        .dropna()
        .sort_index()
    )

    comparison = pd.DataFrame({
        "period": period_data.index.strftime("%Y-%m-%d"),
        "value": period_data.values
    })

    comparison["previous_period_value"] = (
        period_data.shift(1).values
    )

    comparison["percentage_change"] = (
        period_data.pct_change() * 100
    ).values

    comparison = comparison.replace(
        [np.inf, -np.inf],
        np.nan
    )

    comparison = comparison.astype(object).where(
        pd.notna(comparison),
        None
    )

    return comparison.to_dict(orient="records")


# --------------------------------------------------
# STEP 8: MAIN KPI ENGINE
# --------------------------------------------------

def run_kpi_engine(
    df,
    semantic_mapping=None,
    group_columns=None,
    metric_columns=None,
    aggregation="sum",
    date_column=None,
    period_metric=None,
    period_frequency="MS"
):

    validate_dataset(df)

    if semantic_mapping is None:
        semantic_mapping = {}

    if group_columns is None:
        group_columns = []

    if metric_columns is None:
        metric_columns = []

    # 1. Suggest possible business meanings.
    suggestions = suggest_semantic_columns(df)

    # 2. General-purpose KPIs.
    general_kpis = calculate_general_kpis(df)

    # 3. Business-specific KPIs from confirmed mappings.
    business_kpis = calculate_business_kpis(
        df,
        semantic_mapping
    )

    # 4. Group-wise metrics.
    grouped_metrics = None

    if group_columns:

        grouped_metrics = calculate_grouped_metrics(
            df,
            group_columns,
            metric_columns,
            aggregation
        )

    # 5. Period-wise comparison.
    period_comparison = None

    if date_column and period_metric:

        period_comparison = calculate_period_comparison(
            df,
            date_column,
            period_metric,
            aggregation,
            period_frequency
        )

    return {

        "dataset_overview": {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1])
        },

        "semantic_suggestions": suggestions,

        "confirmed_semantic_mapping": semantic_mapping,

        "general_kpis": general_kpis,

        "business_kpis": business_kpis,

        "grouped_metrics": grouped_metrics,

        "period_comparison": period_comparison

    }


# --------------------------------------------------
# STEP 9: TEST THE KPI ENGINE
# --------------------------------------------------

if __name__ == "__main__":

    from backend.data_engine.loader import load_dataset
    from backend.data_engine.cleaning import clean_dataset

    file_path = (
        r"D:\AI_Business_Analytics_Agent\datasets\superstore.csv"
    )

    # Load data.
    df = load_dataset(file_path)

    # Clean data.
    cleaned_df, cleaning_report = clean_dataset(df)

    # First inspect semantic suggestions.
    suggestions = suggest_semantic_columns(cleaned_df)

    print("\n========== SEMANTIC SUGGESTIONS ==========")
    print(suggestions)

    # IMPORTANT:
    # These mappings are examples for a typical Superstore dataset.
    # Verify the actual column names and meanings before using them.

    confirmed_mapping = {}

    if "Sales" in cleaned_df.columns:
        confirmed_mapping["sales"] = "Sales"

    if "Profit" in cleaned_df.columns:
        confirmed_mapping["profit"] = "Profit"

    if "Order ID" in cleaned_df.columns:
        confirmed_mapping["order_id"] = "Order ID"

    # Run KPI engine.
    report = run_kpi_engine(
        cleaned_df,
        semantic_mapping=confirmed_mapping
    )

    print("\n========== GENERAL KPIs ==========")
    print(report["general_kpis"])

    print("\n========== BUSINESS KPIs ==========")
    print(report["business_kpis"])

    print("\n========== CONFIRMED MAPPING ==========")
    print(report["confirmed_semantic_mapping"])

    # Example group analysis.
    # Change these names to columns that actually exist.
    if (
        "Category" in cleaned_df.columns
        and "Sales" in cleaned_df.columns
    ):

        grouped_report = calculate_grouped_metrics(
            cleaned_df,
            group_columns=["Category"],
            metric_columns=["Sales"],
            aggregation="sum"
        )

        print("\n========== CATEGORY-WISE SALES ==========")
        print(grouped_report)

    # Example time-series analysis.
    if (
        "Order Date" in cleaned_df.columns
        and "Sales" in cleaned_df.columns
    ):

        period_report = calculate_period_comparison(
            cleaned_df,
            date_column="Order Date",
            metric_column="Sales",
            aggregation="sum",
            frequency="MS"
        )

        print("\n========== MONTHLY SALES COMPARISON ==========")
        print(period_report)

    print("\nKPI ENGINE COMPLETED SUCCESSFULLY.")
