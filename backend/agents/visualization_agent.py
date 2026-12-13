
from pathlib import Path
import re

import pandas as pd
import numpy as np

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import seaborn as sns


def safe_filename(value):
    """Convert a string into a safe filename."""

    value = re.sub(
        r"[^a-zA-Z0-9_-]+",
        "_",
        str(value)
    )

    return value.strip("_").lower()


def run_visualization_agent(
    df,
    output_dir="outputs/charts",
    question=None,
    max_charts=8
):
    """
    Automatically generate charts from a DataFrame.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("df must be a pandas DataFrame.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    if max_charts < 1:
        raise ValueError("max_charts must be at least 1.")

    output_path = Path(output_dir)
    output_path.mkdir(
        parents=True,
        exist_ok=True
    )

    numeric_columns = list(
        df.select_dtypes(include=np.number).columns
    )

    categorical_columns = list(
        df.select_dtypes(
            include=["object", "category", "bool"]
        ).columns
    )

    datetime_columns = list(
        df.select_dtypes(
            include=["datetime", "datetimetz"]
        ).columns
    )

    # Try to detect date columns stored as text.
    for column in df.columns:

        if column in numeric_columns:
            continue

        if column in categorical_columns:
            continue

        if column in datetime_columns:
            continue

        if "date" in str(column).lower() or "time" in str(column).lower():

            converted = pd.to_datetime(
                df[column],
                errors="coerce"
            )

            if converted.notna().mean() >= 0.7:

                df = df.copy()
                df[column] = converted
                datetime_columns.append(column)

    charts = []

    def save_chart(fig, chart_name, description):

        filename = (
            safe_filename(chart_name) + ".png"
        )

        file_path = output_path / filename

        fig.tight_layout()
        fig.savefig(
            file_path,
            dpi=150,
            bbox_inches="tight"
        )

        plt.close(fig)

        charts.append({
            "chart_name": chart_name,
            "description": description,
            "file_path": str(file_path)
        })

    # -------------------------------------------------
    # 1. Numeric distribution charts
    # -------------------------------------------------

    for column in numeric_columns:

        if len(charts) >= max_charts:
            break

        values = df[column].dropna()

        if values.empty:
            continue

        fig, ax = plt.subplots(figsize=(8, 5))

        sns.histplot(
            values,
            kde=True,
            ax=ax
        )

        ax.set_title(
            f"Distribution of {column}"
        )

        ax.set_xlabel(column)
        ax.set_ylabel("Frequency")

        save_chart(
            fig,
            f"distribution_{column}",
            f"Distribution of numeric column {column}."
        )

    # -------------------------------------------------
    # 2. Categorical comparison charts
    # -------------------------------------------------

    for category in categorical_columns:

        if len(charts) >= max_charts:
            break

        if not numeric_columns:
            break

        metric = numeric_columns[0]

        grouped = (
            df.groupby(
                category,
                dropna=False
            )[metric]
            .sum()
            .sort_values(ascending=False)
            .head(10)
        )

        if grouped.empty:
            continue

        fig, ax = plt.subplots(figsize=(9, 5))

        grouped.plot(
            kind="bar",
            ax=ax
        )

        ax.set_title(
            f"{metric} by {category}"
        )

        ax.set_xlabel(category)
        ax.set_ylabel(f"Total {metric}")

        plt.xticks(rotation=45, ha="right")

        save_chart(
            fig,
            f"{metric}_by_{category}",
            f"Comparison of {metric} across {category}."
        )

    # -------------------------------------------------
    # 3. Date trend charts
    # -------------------------------------------------

    for date_column in datetime_columns:

        if len(charts) >= max_charts:
            break

        if not numeric_columns:
            break

        metric = numeric_columns[0]

        trend_df = df[
            [date_column, metric]
        ].dropna().copy()

        if trend_df.empty:
            continue

        trend_df = (
            trend_df
            .set_index(date_column)[metric]
            .resample("MS")
            .sum()
        )

        if trend_df.empty:
            continue

        fig, ax = plt.subplots(figsize=(9, 5))

        trend_df.plot(
            kind="line",
            marker="o",
            ax=ax
        )

        ax.set_title(
            f"{metric} over time"
        )

        ax.set_xlabel("Date")
        ax.set_ylabel(f"Total {metric}")

        save_chart(
            fig,
            f"{metric}_time_trend",
            f"Monthly trend of {metric} using {date_column}."
        )

    # -------------------------------------------------
    # 4. Correlation heatmap
    # -------------------------------------------------

    if len(charts) < max_charts and len(numeric_columns) >= 2:

        correlation_matrix = df[
            numeric_columns
        ].corr()

        fig, ax = plt.subplots(figsize=(9, 6))

        sns.heatmap(
            correlation_matrix,
            annot=True,
            cmap="coolwarm",
            fmt=".2f",
            ax=ax
        )

        ax.set_title(
            "Numeric Feature Correlation"
        )

        save_chart(
            fig,
            "correlation_heatmap",
            "Correlation heatmap of numeric columns."
        )

    # -------------------------------------------------
    # 5. Numeric relationship charts
    # -------------------------------------------------

    if len(charts) < max_charts and len(numeric_columns) >= 2:

        x_column = numeric_columns[0]
        y_column = numeric_columns[1]

        fig, ax = plt.subplots(figsize=(8, 5))

        sns.scatterplot(
            data=df,
            x=x_column,
            y=y_column,
            ax=ax
        )

        ax.set_title(
            f"{y_column} vs {x_column}"
        )

        save_chart(
            fig,
            f"scatter_{x_column}_{y_column}",
            f"Relationship between {x_column} and {y_column}."
        )

    return {
        "status": "success",
        "question": question,
        "total_charts": len(charts),
        "charts": charts,
        "output_directory": str(output_path),
        "numeric_columns": numeric_columns,
        "categorical_columns": categorical_columns,
        "datetime_columns": datetime_columns
    }
