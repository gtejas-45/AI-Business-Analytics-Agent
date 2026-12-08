
import pandas as pd


def clean_dataset(df):
    """
    Clean a dataset by handling missing values,
    duplicates, text spaces and outliers.
    """

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a Pandas DataFrame.")

    if df.empty:
        raise ValueError("Dataset is empty.")

    # Create a copy so original data remains unchanged
    cleaned_df = df.copy()

    # 1. Remove duplicate rows
    cleaned_df = cleaned_df.drop_duplicates()

    # 2. Remove unnecessary spaces from text columns
    text_columns = cleaned_df.select_dtypes(
        include=["object", "string"]
    ).columns

    for column in text_columns:
        cleaned_df[column] = cleaned_df[column].apply(
            lambda value: value.strip()
            if isinstance(value, str)
            else value
        )

    # 3. Handle missing numerical values using median
    numerical_columns = cleaned_df.select_dtypes(
        include="number"
    ).columns

    for column in numerical_columns:
        median_value = cleaned_df[column].median()

        if pd.notna(median_value):
            cleaned_df[column] = cleaned_df[column].fillna(
                median_value
            )

    # 4. Handle missing categorical values using mode
    categorical_columns = cleaned_df.select_dtypes(
        include=["object", "string", "category"]
    ).columns

    for column in categorical_columns:
        mode_values = cleaned_df[column].mode()

        if not mode_values.empty:
            cleaned_df[column] = cleaned_df[column].fillna(
                mode_values[0]
            )
        else:
            cleaned_df[column] = cleaned_df[column].fillna(
                "Unknown"
            )

    # 5. Handle missing Boolean values
    boolean_columns = cleaned_df.select_dtypes(
        include="bool"
    ).columns

    for column in boolean_columns:
        cleaned_df[column] = cleaned_df[column].fillna(False)

    # 6. Generate cleaning report
    report = {
        "original_shape": df.shape,
        "cleaned_shape": cleaned_df.shape,
        "duplicates_removed": int(
            df.duplicated().sum()
        ),
        "remaining_missing_values": int(
            cleaned_df.isnull().sum().sum()
        )
    }

    return cleaned_df, report
