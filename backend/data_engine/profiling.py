
import pandas as pd


def profile_dataset(df):

    """
    Analyze the structure and quality of any valid dataset.

    Supports:
    - Numerical columns
    - Categorical columns
    - Mixed data types
    - Missing values
    - Duplicate rows
    - Datasets without numerical or categorical columns
    """

    # Step 1: Validate DataFrame

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError(
            "The uploaded dataset is empty or contains no columns."
        )

    if len(df.columns) == 0:
        raise ValueError("The dataset does not contain any columns.")

    # Step 2: Basic dataset information

    total_rows = len(df)
    total_columns = len(df.columns)
    total_cells = total_rows * total_columns

    # Step 3: Missing value analysis

    missing_values = df.isnull().sum()

    missing_percentage = (
        missing_values / total_rows
    ) * 100

    total_missing = int(missing_values.sum())

    # Step 4: Duplicate analysis

    duplicate_rows = int(df.duplicated().sum())

    duplicate_percentage = (
        duplicate_rows / total_rows
    ) * 100

    # Step 5: Data type analysis

    data_types = df.dtypes.astype(str)

    # Step 6: Unique value analysis

    unique_values = df.nunique()

    # Step 7: Column-wise profiling

    column_profiles = []

    for column in df.columns:

        column_info = {

            "column_name": str(column),

            "data_type": str(df[column].dtype),

            "non_null_count": int(df[column].count()),

            "missing_count": int(df[column].isnull().sum()),

            "missing_percentage": round(
                float(missing_percentage[column]), 2
            ),

            "unique_values": int(df[column].nunique()),

            "sample_values": [
                str(value)
                for value in df[column].dropna().unique()[:5]
            ]

        }

        column_profiles.append(column_info)

    # Step 8: Numerical column statistics

    numerical_columns = df.select_dtypes(
        include="number"
    )

    if len(numerical_columns.columns) > 0:

        numerical_summary = (
            numerical_columns.describe().round(2)
        )

    else:

        numerical_summary = pd.DataFrame()

    # Step 9: Categorical column statistics

    categorical_columns = df.select_dtypes(
        include=["object", "category", "bool", "string"]
    )

    if len(categorical_columns.columns) > 0:

        categorical_summary = categorical_columns.describe()

    else:

        categorical_summary = pd.DataFrame()

    # Step 10: Detect constant columns

    constant_columns = [

        column
        for column in df.columns
        if df[column].nunique(dropna=False) <= 1

    ]

    # Step 11: Memory usage

    memory_usage_mb = (
        df.memory_usage(deep=True).sum() / (1024 ** 2)
    )

    # Step 12: Generate profiling report

    report = {

        "dataset_overview": {

            "total_rows": total_rows,

            "total_columns": total_columns,

            "total_cells": total_cells,

            "memory_usage_mb": round(
                float(memory_usage_mb), 2
            )

        },

        "data_quality": {

            "total_missing_values": total_missing,

            "missing_percentage": round(
                (total_missing / total_cells) * 100, 2
            ),

            "duplicate_rows": duplicate_rows,

            "duplicate_percentage": round(
                duplicate_percentage, 2
            )

        },

        "column_profiles": column_profiles,

        "data_types": data_types,

        "unique_values": unique_values,

        "numerical_summary": numerical_summary,

        "categorical_summary": categorical_summary,

        "constant_columns": constant_columns

    }

    return report


# Run profiling module directly

if __name__ == "__main__":

    from backend.data_engine.loader import load_dataset

    file_path = (
        r"D:\AI_Business_Analytics_Agent\datasets\superstore.csv"
    )

    df = load_dataset(file_path)

    report = profile_dataset(df)

    print("\n========== DATASET PROFILING REPORT ==========")

    print("\nDATASET OVERVIEW")
    print(report["dataset_overview"])

    print("\nDATA QUALITY")
    print(report["data_quality"])

    print("\nCOLUMN PROFILES")

    for column in report["column_profiles"]:
        print(column)

    print("\nDATA TYPES")
    print(report["data_types"])

    print("\nUNIQUE VALUES")
    print(report["unique_values"])

    print("\nNUMERICAL SUMMARY")
    print(report["numerical_summary"])

    print("\nCATEGORICAL SUMMARY")
    print(report["categorical_summary"])

    print("\nCONSTANT COLUMNS")
    print(report["constant_columns"])
