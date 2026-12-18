
import re
from itertools import combinations
from pathlib import Path

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns


def detect_column_types(df):
    """
    Automatically identify numerical, categorical
    and datetime columns.
    """

    numerical_columns = df.select_dtypes(
        include=["number"]
    ).columns.tolist()

    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool", "string"]
    ).columns.tolist()

    datetime_columns = df.select_dtypes(
        include=["datetime", "datetimetz"]
    ).columns.tolist()

    # Try to identify date columns stored as text.
    for column in categorical_columns:

        non_null = df[column].dropna()

        if len(non_null) < 3:
            continue

        name_suggests_date = any(
            word in column.lower()
            for word in ["date", "time", "timestamp"]
        )

        parsed_dates = pd.to_datetime(
            non_null,
            errors="coerce"
        )

        success_rate = parsed_dates.notna().mean()

        if name_suggests_date or success_rate >= 0.90:

            if success_rate >= 0.90:
                datetime_columns.append(column)

    # Remove detected date columns from categorical columns.
    categorical_columns = [
        column
        for column in categorical_columns
        if column not in datetime_columns
    ]

    return {
        "numerical": numerical_columns,
        "categorical": categorical_columns,
        "datetime": datetime_columns
    }


def analyze_numerical_columns(df, numerical_columns):
    """
    Generate numerical statistics and IQR-based
    potential outlier counts.
    """

    numerical_report = {}

    for column in numerical_columns:

        series = pd.to_numeric(
            df[column],
            errors="coerce"
        ).dropna()

        if series.empty:
            continue

        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)

        iqr = q3 - q1

        lower_limit = q1 - (1.5 * iqr)
        upper_limit = q3 + (1.5 * iqr)

        outlier_count = int(
            (
                (series < lower_limit) |
                (series > upper_limit)
            ).sum()
        )

        numerical_report[column] = {
            "count": int(series.count()),
            "mean": round(float(series.mean()), 2),
            "median": round(float(series.median()), 2),
            "mode": round(float(series.mode().iloc[0]), 2),
            "standard_deviation": round(float(series.std()), 2),
            "minimum": round(float(series.min()), 2),
            "maximum": round(float(series.max()), 2),
            "skewness": round(float(series.skew()), 2),
            "kurtosis": round(float(series.kurt()), 2),
            "q1": round(float(q1), 2),
            "q3": round(float(q3), 2),
            "potential_outliers": outlier_count,
            "outlier_lower_limit": round(float(lower_limit), 2),
            "outlier_upper_limit": round(float(upper_limit), 2)
        }

    return numerical_report


def analyze_categorical_columns(df, categorical_columns):
    """
    Analyze frequency and unique values in categorical columns.
    """

    categorical_report = {}

    for column in categorical_columns:

        series = df[column].dropna()

        value_counts = series.value_counts().head(10)

        categorical_report[column] = {
            "count": int(series.count()),
            "unique_values": int(series.nunique()),
            "most_frequent_value": (
                str(value_counts.index[0])
                if not value_counts.empty else None
            ),
            "most_frequent_count": (
                int(value_counts.iloc[0])
                if not value_counts.empty else 0
            ),
            "top_10_values": {
                str(key): int(value)
                for key, value in value_counts.items()
            }
        }

    return categorical_report


def generate_univariate_charts(
    df,
    column_types,
    output_dir
):
    """
    Generate histograms, boxplots and category
    frequency charts.
    """

    chart_paths = []

    numerical_columns = column_types["numerical"]
    categorical_columns = column_types["categorical"]

    # Numerical charts
    for column in numerical_columns:

        series = pd.to_numeric(
            df[column],
            errors="coerce"
        ).dropna()

        if series.empty:
            continue

        safe_name = re.sub(
            r"[^A-Za-z0-9_-]+",
            "_",
            str(column)
        )

        # Histogram
        fig, ax = plt.subplots(figsize=(8, 5), facecolor="white")
        ax.set_facecolor("white")

        sns.histplot(
            series,
            kde=True,
            ax=ax,
        )

        ax.set_title(f"Distribution of {column}", fontweight="bold", pad=10)
        ax.set_xlabel(column)
        ax.set_ylabel("Frequency")
        ax.grid(axis="y", alpha=0.25)
        plt.tight_layout()

        path = output_dir / f"{safe_name}_histogram.png"

        plt.savefig(path, dpi=160, facecolor="white")
        plt.close()

        chart_paths.append(str(path))

        # Boxplot
        fig, ax = plt.subplots(figsize=(8, 4), facecolor="white")
        ax.set_facecolor("white")

        sns.boxplot(x=series, ax=ax)

        ax.set_title(f"Boxplot of {column}", fontweight="bold", pad=10)
        ax.set_xlabel(column)
        ax.grid(axis="x", alpha=0.25)
        plt.tight_layout()

        path = output_dir / f"{safe_name}_boxplot.png"

        plt.savefig(path, dpi=160, facecolor="white")
        plt.close()

        chart_paths.append(str(path))

    # Categorical charts
    for column in categorical_columns:

        counts = df[column].value_counts().head(15)

        if counts.empty:
            continue

        safe_name = re.sub(
            r"[^A-Za-z0-9_-]+",
            "_",
            str(column)
        )

        fig, ax = plt.subplots(figsize=(9, 5), facecolor="white")
        ax.set_facecolor("white")

        sns.barplot(
            x=counts.index.astype(str),
            y=counts.values,
            ax=ax,
        )

        ax.set_title(f"Top Categories in {column}", fontweight="bold", pad=10)
        ax.set_xlabel(column)
        ax.set_ylabel("Frequency")
        ax.grid(axis="y", alpha=0.25)
        plt.xticks(rotation=45, ha="right")
        plt.tight_layout()

        path = output_dir / f"{safe_name}_frequency.png"

        plt.savefig(path, dpi=160, facecolor="white")
        plt.close()

        chart_paths.append(str(path))

    return chart_paths


def generate_bivariate_charts(
    df,
    column_types,
    output_dir
):
    """
    Generate scatter plots for numerical pairs
    and boxplots for categorical vs numerical data.
    """

    chart_paths = []

    numerical_columns = column_types["numerical"]
    categorical_columns = column_types["categorical"]

    # Numerical vs numerical
    pairs = list(
        combinations(numerical_columns[:5], 2)
    )

    for x_column, y_column in pairs:

        plot_df = df[
            [x_column, y_column]
        ].apply(
            pd.to_numeric,
            errors="coerce"
        ).dropna()

        if plot_df.empty:
            continue

        fig, ax = plt.subplots(figsize=(8, 5), facecolor="white")
        ax.set_facecolor("white")

        sns.scatterplot(
            data=plot_df,
            x=x_column,
            y=y_column,
            ax=ax,
        )

        ax.set_title(f"{x_column} vs {y_column}", fontweight="bold", pad=10)
        ax.grid(alpha=0.25)
        plt.tight_layout()

        path = output_dir / (
            f"scatter_{x_column}_{y_column}.png"
        )

        plt.savefig(path, dpi=160, facecolor="white")
        plt.close()

        chart_paths.append(str(path))

    # Categorical vs numerical
    for category_column in categorical_columns[:3]:

        for numerical_column in numerical_columns[:3]:

            plot_df = df[
                [category_column, numerical_column]
            ].copy()

            plot_df[numerical_column] = pd.to_numeric(
                plot_df[numerical_column],
                errors="coerce"
            )

            plot_df = plot_df.dropna()

            # Limit chart to the 10 most frequent categories.
            top_categories = (
                plot_df[category_column]
                .value_counts()
                .head(10)
                .index
            )

            plot_df = plot_df[
                plot_df[category_column].isin(top_categories)
            ]

            if plot_df.empty:
                continue

            fig, ax = plt.subplots(figsize=(9, 5), facecolor="white")
            ax.set_facecolor("white")

            sns.boxplot(
                data=plot_df,
                x=category_column,
                y=numerical_column,
                ax=ax,
            )

            ax.set_title(
                f"{numerical_column} by {category_column}",
                fontweight="bold",
                pad=10,
            )
            ax.grid(axis="y", alpha=0.25)

            plt.xticks(rotation=45, ha="right")
            plt.tight_layout()

            safe_category = re.sub(
                r"[^A-Za-z0-9_-]+",
                "_",
                str(category_column)
            )

            safe_numeric = re.sub(
                r"[^A-Za-z0-9_-]+",
                "_",
                str(numerical_column)
            )

            path = output_dir / (
                f"box_{safe_category}_{safe_numeric}.png"
            )

            plt.savefig(path, dpi=160, facecolor="white")
            plt.close()

            chart_paths.append(str(path))

    return chart_paths


def generate_correlation_analysis(
    df,
    numerical_columns,
    output_dir
):
    """
    Calculate numerical correlations and generate a heatmap.
    """

    if len(numerical_columns) < 2:
        return None, None

    correlation = df[
        numerical_columns
    ].corr()

    fig, ax = plt.subplots(figsize=(10, 7), facecolor="white")
    ax.set_facecolor("white")

    sns.heatmap(
        correlation,
        annot=True,
        cmap="coolwarm",
        fmt=".2f",
        linewidths=0.5,
        ax=ax,
    )

    ax.set_title("Correlation Heatmap", fontweight="bold", pad=12)
    plt.tight_layout()

    path = output_dir / "correlation_heatmap.png"

    plt.savefig(path, dpi=160, facecolor="white")
    plt.close()

    return correlation.round(2).to_dict(), str(path)


def generate_time_series_chart(
    df,
    datetime_columns,
    numerical_columns,
    output_dir
):
    """
    Generate monthly average trends when a usable
    date column and numerical column are available.
    """

    chart_paths = []

    if not datetime_columns or not numerical_columns:
        return chart_paths

    date_column = datetime_columns[0]
    numeric_column = numerical_columns[0]

    working_df = df[
        [date_column, numeric_column]
    ].copy()

    working_df[date_column] = pd.to_datetime(
        working_df[date_column],
        errors="coerce"
    )

    working_df[numeric_column] = pd.to_numeric(
        working_df[numeric_column],
        errors="coerce"
    )

    working_df = working_df.dropna()

    if working_df.empty:
        return chart_paths

    monthly_data = (
        working_df
        .groupby(
            pd.Grouper(
                key=date_column,
                freq="MS"
            )
        )[numeric_column]
        .mean()
        .dropna()
    )

    if monthly_data.empty:
        return chart_paths

    fig, ax = plt.subplots(figsize=(10, 5), facecolor="white")
    ax.set_facecolor("white")

    sns.lineplot(
        x=monthly_data.index,
        y=monthly_data.values,
        marker="o",
        ax=ax,
    )

    ax.set_title(
        f"Monthly Average {numeric_column}",
        fontweight="bold",
        pad=10,
    )

    ax.set_xlabel("Month")
    ax.set_ylabel(f"Average {numeric_column}")
    ax.grid(alpha=0.25)
    plt.xticks(rotation=45)
    plt.tight_layout()

    path = output_dir / "monthly_trend.png"

    plt.savefig(path, dpi=160, facecolor="white")
    plt.close()

    chart_paths.append(str(path))

    return chart_paths


def run_eda(df, output_dir=None):
    """
    Main EDA function.

    Input:
        df: cleaned Pandas DataFrame
        output_dir: optional folder for saving charts

    Output:
        Dictionary containing EDA results and chart paths.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("Cannot perform EDA on an empty dataset.")

    if output_dir is None:
        output_dir = (
            Path(__file__).resolve().parents[2]
            / "reports"
            / "eda"
        )
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(
        parents=True,
        exist_ok=True
    )

    # Step 1: Identify column types
    column_types = detect_column_types(df)

    # Step 2: Numerical analysis
    numerical_report = analyze_numerical_columns(
        df,
        column_types["numerical"]
    )

    # Step 3: Categorical analysis
    categorical_report = analyze_categorical_columns(
        df,
        column_types["categorical"]
    )

    # Step 4: Correlation analysis
    correlation_report, correlation_chart = (
        generate_correlation_analysis(
            df,
            column_types["numerical"],
            output_dir
        )
    )

    # Step 5: Univariate charts
    univariate_charts = generate_univariate_charts(
        df,
        column_types,
        output_dir
    )

    # Step 6: Bivariate charts
    bivariate_charts = generate_bivariate_charts(
        df,
        column_types,
        output_dir
    )

    # Step 7: Time-series charts
    time_series_charts = generate_time_series_chart(
        df,
        column_types["datetime"],
        column_types["numerical"],
        output_dir
    )

    all_charts = (
        univariate_charts
        + bivariate_charts
        + time_series_charts
    )

    if correlation_chart:
        all_charts.append(correlation_chart)

    # Step 8: Final EDA report
    report = {
        "dataset_overview": {
            "rows": int(df.shape[0]),
            "columns": int(df.shape[1])
        },
        "detected_columns": column_types,
        "numerical_analysis": numerical_report,
        "categorical_analysis": categorical_report,
        "correlation_analysis": correlation_report,
        "generated_charts": all_charts
    }

    return report


if __name__ == "__main__":

    from backend.data_engine.loader import load_dataset
    from backend.data_engine.cleaning import clean_dataset

    file_path = (
        r"D:\AI_Business_Analytics_Agent\datasets\superstore.csv"
    )

    # Load dataset using Module 1
    df = load_dataset(file_path)

    # Clean dataset using Module 3
    cleaned_df, cleaning_report = clean_dataset(df)

    # Run EDA
    eda_report = run_eda(cleaned_df)

    print("\n========== EDA REPORT ==========")

    print("\nDATASET OVERVIEW")
    print(eda_report["dataset_overview"])

    print("\nDETECTED COLUMNS")
    print(eda_report["detected_columns"])

    print("\nNUMERICAL ANALYSIS")
    for column, details in eda_report["numerical_analysis"].items():
        print(f"\n{column}")
        print(details)

    print("\nCATEGORICAL ANALYSIS")
    for column, details in eda_report["categorical_analysis"].items():
        print(f"\n{column}")
        print(details)

    print("\nCORRELATION ANALYSIS")
    print(eda_report["correlation_analysis"])

    print("\nGENERATED CHARTS")
    for chart in eda_report["generated_charts"]:
        print(chart)

    print("\nEDA COMPLETED SUCCESSFULLY.")
