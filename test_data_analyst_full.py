
import json
from pathlib import Path

import pandas as pd

from backend.agents.data_analyst_agent import run_data_analyst_agent


# --------------------------------------------------
# 1. CREATE A TEST DATASET
# --------------------------------------------------

df = pd.DataFrame({
    "Product": [
        "Laptop",
        "Phone",
        "Chair",
        "Desk",
        "Monitor",
        "Keyboard"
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
        8000
    ],
    "Profit": [
        10000,
        6000,
        1000,
        2000,
        9000,
        1500
    ]
})


# --------------------------------------------------
# 2. CONFIGURE THE AGENT
# --------------------------------------------------

question = """
Analyze this business dataset.

1. Calculate total sales and total profit.
2. Find the category with the highest sales.
3. Compare sales and profit across categories.
4. Identify important patterns in the dataset.
5. Provide evidence-based business observations.
"""

output_dir = (
    Path("reports")
    / "agent_test"
)

print("\n========== DATA ANALYST AGENT TEST ==========")

print("\nDataset:")
print(df)

# --------------------------------------------------
# 3. RUN THE AGENT WITHOUT GEMINI
# --------------------------------------------------

result = run_data_analyst_agent(
    question=question,
    df=df,
    use_gemini=False,
    semantic_mapping={
        "sales": "Sales",
        "profit": "Profit"
    },
    group_columns=["Category"],
    metric_columns=["Sales", "Profit"],
    aggregation="sum",
    output_dir=output_dir
)


# --------------------------------------------------
# 4. DISPLAY RESULTS
# --------------------------------------------------

print("\n========== AGENT STATUS ==========")

print("Overall status:", result.get("status"))

print("\nModule status:")

print(
    json.dumps(
        result.get("module_status", {}),
        indent=4
    )
)

print("\n========== DATASET OVERVIEW ==========")

print(
    json.dumps(
        result.get("dataset_overview", {}),
        indent=4,
        default=str
    )
)

print("\n========== KPI REPORT ==========")

print(
    json.dumps(
        result.get("kpi_report", {}),
        indent=4,
        default=str
    )
)

print("\n========== ERRORS ==========")

print(
    json.dumps(
        result.get("errors", []),
        indent=4
    )
)

print("\n========== WARNINGS ==========")

print(
    json.dumps(
        result.get("warnings", []),
        indent=4
    )
)

print("\n========== GENERATED EDA CHARTS ==========")

eda_report = result.get("eda_report", {})

print(
    json.dumps(
        eda_report.get("generated_charts", []),
        indent=4,
        default=str
    )
)


# --------------------------------------------------
# 5. FINAL TEST RESULT
# --------------------------------------------------

if result.get("status") == "success":

    print("\nDATA ANALYST AGENT TEST PASSED")

else:

    print("\nDATA ANALYST AGENT TEST NEEDS FIXING")

    raise SystemExit(1)
