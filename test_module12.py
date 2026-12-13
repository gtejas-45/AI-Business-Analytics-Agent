
import pandas as pd

from backend.agents.workflow import run_business_workflow


# =====================================================
# TEST 1: CREATE SAMPLE DATASET
# =====================================================

df = pd.DataFrame({

    "Product": [
        "Laptop", "Phone", "Chair", "Desk",
        "Laptop", "Phone", "Chair", "Desk",
        "Laptop", "Phone"
    ],

    "Category": [
        "Technology", "Technology", "Furniture", "Furniture",
        "Technology", "Technology", "Furniture", "Furniture",
        "Technology", "Technology"
    ],

    "Sales": [
        50000, 30000, 12000, 15000,
        45000, 35000, 10000, 18000,
        55000, 25000
    ],

    "Profit": [
        10000, 6000, 1000, 2000,
        9000, 7000, 500, 3000,
        12000, 4000
    ]

})


# =====================================================
# TEST 2: ANALYTICS QUESTION
# =====================================================

analytics_question = (
    "Which category has the highest total sales "
    "and which category has the lowest total profit?"
)

print("\n========== TEST 1: ANALYTICS ROUTE ==========")

analytics_result = run_business_workflow(
    question=analytics_question,
    df=df,
    thread_id="module12-analytics-test"
)

print("\nSelected route:")
print(analytics_result["route"])

print("\nFinal answer:")
print(analytics_result["final_answer"])


# =====================================================
# TEST 3: GENERAL QUESTION
# =====================================================

general_question = (
    "Explain the difference between descriptive "
    "analytics and predictive analytics."
)

print("\n========== TEST 2: GENERAL ROUTE ==========")

general_result = run_business_workflow(
    question=general_question,
    df=None,
    thread_id="module12-general-test"
)

print("\nSelected route:")
print(general_result["route"])

print("\nFinal answer:")
print(general_result["final_answer"])


# =====================================================
# TEST 4: VALIDATE RESULTS
# =====================================================

assert analytics_result["route"] == "analytics"

assert general_result["route"] == "general"

assert analytics_result["final_answer"]

assert general_result["final_answer"]

print("\n========================================")
print("MODULE 12 TESTS COMPLETED SUCCESSFULLY")
print("========================================")
