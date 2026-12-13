
import pandas as pd

from backend.agents.business_tools import create_business_tools


df = pd.DataFrame({
    "Department": ["IT", "HR", "IT", "Sales", "HR"],
    "Salary": [60000, 40000, 70000, 50000, 45000],
    "Experience": [3, 2, 5, 4, 3]
})

tools = create_business_tools(df)

print("\n========== AVAILABLE TOOLS ==========")

for tool in tools:
    print(tool.name)

print("\n========== TEST DATASET OVERVIEW ==========")

overview = tools[0].invoke({})
print(overview)

print("\n========== TEST GROUP METRICS ==========")

group_result = tools[2].invoke({
    "group_column": "Department",
    "metric_column": "Salary",
    "aggregation": "mean"
})

print(group_result)

print("\n========== TEST COMPLETED ==========")
