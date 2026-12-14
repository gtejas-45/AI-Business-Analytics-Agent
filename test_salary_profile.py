
from backend.data_engine.loader import load_dataset
from backend.data_engine.profiling import profile_dataset


file_path = (
    r"D:\JupyterProjects\datasets\Salary_Data_multi.csv"
)

print("\n========== SALARY DATASET PROFILE TEST ==========")

# Load dataset
df = load_dataset(file_path)

print("\nDataset Shape:")
print(df.shape)

print("\nColumn Names:")
print(df.columns.tolist())

# Generate profile
report = profile_dataset(df)

print("\nDataset Overview:")
print(report["dataset_overview"])

print("\nData Quality:")
print(report["data_quality"])

print("\nNumerical Summary:")
print(report["numerical_summary"])

print("\nCategorical Summary:")
print(report["categorical_summary"])

print("\nColumn Profiles:")

for column in report["column_profiles"]:
    print(column)

print("\nPROFILE TEST COMPLETED SUCCESSFULLY")
