
from backend.agents.sql_agent import run_sql_agent


print("\n========== SQL AGENT TEST ==========")

question = "How many datasets are currently stored in the database?"

print("\nUser question:")
print(question)

try:

    result = run_sql_agent(question)

    print("\n========== GENERATED SQL ==========")
    print(result["generated_sql"])

    print("\n========== DATABASE RESULTS ==========")
    print(result["query_results"])

    print("\n========== AI EXPLANATION ==========")
    print(result["answer"])

    print("\n========== EXECUTION STATUS ==========")
    print("Model:", result["model"])
    print("Status:", result["status"])

    print("\nSQL AGENT TEST COMPLETED")

except Exception as error:

    print("\nSQL AGENT TEST FAILED")
    print(type(error).__name__, str(error))

    raise
