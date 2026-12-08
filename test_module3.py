
import pandas as pd

from sklearn.model_selection import train_test_split

from backend.data_engine.cleaning import clean_dataset
from backend.data_engine.preprocessing import preprocess_data


# Sample dataset
df = pd.DataFrame({
    "Age": [25, 30, None, 35, 40, 30, 28, 45],
    "Salary": [25000, 40000, 35000, None, 60000, 40000, 32000, 70000],
    "Department": [
        "HR", "IT", "HR", "Finance",
        "IT", "IT", "HR", "Finance"
    ],
    "Experience": [1, 3, 2, 5, 10, 3, 2, 12]
})

print("ORIGINAL DATA")
print(df)

# Step 1: Clean the dataset
cleaned_df, report = clean_dataset(df)

print("\nCLEANING REPORT")
print(report)

print("\nCLEANED DATA")
print(cleaned_df)

# Step 2: Separate input features
X = cleaned_df.drop(columns=["Salary"])

# Step 3: Split data
X_train, X_test = train_test_split(
    X,
    test_size=0.25,
    random_state=42
)

# Step 4: Preprocess data
X_train_processed, X_test_processed, preprocessor = (
    preprocess_data(X_train, X_test)
)

print("\nPREPROCESSING RESULTS")
print("Training shape:", X_train_processed.shape)
print("Testing shape:", X_test_processed.shape)

print("\nPreprocessing completed successfully!")
