
import json
import pandas as pd

from backend.agents.tool_calling import ask_with_tools


# Sample business dataset
df = pd.DataFrame({
    "Category": [
        "Technology",
        "Technology",
        "Furniture",
        "Furniture",
        "Office Supplies",
        "Office Supplies"
    ],
    "Sales": [
        1200,
        800,
        700,
        500,
        400,
        600
    ],
    "Profit": [
        300,
        200,
        100,
        -50,
        80,
        120
    ]
})


question = (
    "Find the category with the highest total sales "
    "and the category with the lowest total profit. "
    "Show the calculated values and explain the results."
)


print("\n========== GROQ TOOL CALLING TEST ==========")

print("\nDataset:")
print(df)

print("\nUser question:")
print(question)

result = ask_with_tools(
    question=question,
    df=df,
    max_tool_rounds=4
)

print("\n========== FINAL BUSINESS ANALYSIS ==========")

print(result["answer"])

print("\n========== EXECUTION DETAILS ==========")

print("Model:", result["model"])
print("Status:", result["status"])
print("Tool rounds:", result["tool_call_rounds"])

print("\nTools executed:")

for tool in result["tools_executed"]:
    print(json.dumps(tool, indent=4))

print("\n========== TEST COMPLETED ==========")
