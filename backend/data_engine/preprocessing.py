
import pandas as pd

from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder


def preprocess_data(X_train, X_test):

    """
    Prepare training and testing data for Machine Learning.
    """

    if not isinstance(X_train, pd.DataFrame):
        raise TypeError("X_train must be a DataFrame.")

    if not isinstance(X_test, pd.DataFrame):
        raise TypeError("X_test must be a DataFrame.")

    if X_train.empty or X_test.empty:
        raise ValueError("Training and testing data cannot be empty.")

    if list(X_train.columns) != list(X_test.columns):
        raise ValueError("Training and testing columns must match.")

    # 1. Identify numerical columns
    numerical_columns = X_train.select_dtypes(
        include="number"
    ).columns.tolist()

    # 2. Identify categorical columns
    categorical_columns = X_train.select_dtypes(
        include=["object", "category", "bool", "string"]
    ).columns.tolist()

    # 3. Numerical preprocessing
    numerical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])

    # 4. Categorical preprocessing
    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    # 5. Combine both pipelines
    preprocessor = ColumnTransformer([
        ("numerical", numerical_pipeline, numerical_columns),
        ("categorical", categorical_pipeline, categorical_columns)
    ])

    # 6. Fit only on training data
    X_train_processed = preprocessor.fit_transform(X_train)

    # 7. Apply the same transformations to testing data
    X_test_processed = preprocessor.transform(X_test)

    return X_train_processed, X_test_processed, preprocessor
