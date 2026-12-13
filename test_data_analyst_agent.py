
import pandas as pd

from backend.agents.data_analyst_agent import (
    run_data_analyst_agent
)


# =====================================================
# 1. CREATE SAMPLE RETAIL DATASET
# =====================================================

df = pd.DataFrame({

    "Product": [
        "Laptop",
        "Phone",
        "Chair",
        "Desk",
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
        35000,
        10000,
        18000,
        55000,
        25000
    ],

    "Profit": [
        10000,
        6000,
        1000,
        2000,
        9000,
        7000,
        500,
        3000,
        12000,
        4000
    ]

})


# =====================================================
# 2. ASK BUSINESS QUESTION
# =====================================================

question = (
    "Analyze this dataset. "
    "Find the category with the highest total sales "
    "and the category with the lowest total profit. "
    "Explain the results with supporting calculations."
)


# =====================================================
# 3. EXECUTE DATA ANALYST AGENT
# =====================================================

result = run_data_analyst_agent(

    question=question,

    df=df

)


# =====================================================
# 4. DISPLAY RESULT
# =====================================================

print("\n========== AGENT RESULT ==========")

print("Agent:", result["agent"])

print("Status:", result["status"])

print("\nAnswer:")

print(result["answer"])


if result["status"] == "success":

    print("\nData Analyst Agent test passed.")

else:

    print("\nData Analyst Agent test failed.")

    print(result.get("error"))
