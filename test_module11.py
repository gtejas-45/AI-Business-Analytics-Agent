
import pandas as pd

from backend.agents.tool_calling import ask_with_tools


# ----------------------------------------
# STEP 1: CREATE SAMPLE DATASET
# ----------------------------------------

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


# ----------------------------------------
# STEP 2: ASK GEMINI A BUSINESS QUESTION
# ----------------------------------------

question = (
    "Which category has the highest total sales "
    "and which category has the lowest total profit? "
    "Use the dataset to calculate the answer."
)


# ----------------------------------------
# STEP 3: RUN GEMINI WITH PYTHON TOOLS
# ----------------------------------------

print("\n========== MODULE 11 TEST ==========")

print("\nDataset:")
print(df.head())

print("\nUser Question:")
print(question)

result = ask_with_tools(
    question=question,
    df=df
)


# ----------------------------------------
# STEP 4: DISPLAY RESULT
# ----------------------------------------

print("\n========== GEMINI BUSINESS ANALYSIS ==========")

print("\nAnswer:")
print(result["answer"])

print("\nTools Executed:")

for tool in result["tools_executed"]:
    print("\nTool:", tool["tool_name"])
    print("Arguments:", tool["arguments"])

print("\nModel:", result["model"])

print("\nTool Calling Test Completed!")
