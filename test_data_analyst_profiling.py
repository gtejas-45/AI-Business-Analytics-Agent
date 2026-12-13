
import pandas as pd

from backend.agents.data_analyst_agent import (
    run_data_analyst_agent
)


# =====================================================
# 1. CREATE TEST DATASET
# =====================================================

df = pd.DataFrame({

    "Product": [
        "Laptop",
        "Phone",
        "Chair",
        "Desk",
        "Laptop",
        "Phone"
    ],

    "Category": [
        "Technology",
        "Technology",
        "Furniture",
        "Furniture",
        "Technology",
        "Technology"
    ],

    "Sales": [
        50000,
        30000,
        12000,
        15000,
        45000,
        35000
    ],

    "Profit": [
        10000,
        6000,
        1000,
        2000,
        9000,
        7000
    ]

})


# =====================================================
# 2. ANALYTICAL QUESTION
# =====================================================

question = (
    "Profile this dataset and identify its data quality."
)


# =====================================================
# 3. RUN AGENT WITHOUT GEMINI
# =====================================================

result = run_data_analyst_agent(

    question=question,

    df=df,

    use_gemini=False

)


# =====================================================
# 4. DISPLAY RESULTS
# =====================================================

print("\n========== DATA ANALYST PROFILE RESULT ==========")

print("Agent:", result["agent"])

print("Status:", result["status"])

print("\nDataset Overview:")

print(result["profiling_report"]["dataset_overview"])

print("\nData Quality:")

print(result["profiling_report"]["data_quality"])

print("\nColumn Profiles:")

for column in result["profiling_report"]["column_profiles"]:

    print(column)


# =====================================================
# 5. VALIDATE RESULTS
# =====================================================

assert result["status"] == "success"

assert result["dataset_rows"] == 6

assert result["dataset_columns"] == 4

assert result["profiling_report"]["data_quality"][
    "total_missing_values"
] == 0

print("\n======================================")

print("DATA ANALYST PROFILING TEST PASSED")

print("======================================")
