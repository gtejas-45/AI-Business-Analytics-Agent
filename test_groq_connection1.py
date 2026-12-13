
from backend.agents.llm_client import (
    llm,
    MODEL_NAME,
    test_llm_connection
)


print("\n========== GROQ LLM TEST ==========")

print("Selected model:", MODEL_NAME)

print("\nTesting connection...")

try:

    response = test_llm_connection()

    print("\n========== MODEL RESPONSE ==========")

    print(response)

    print("\nGROQ CONNECTION SUCCESSFUL")

except Exception as error:

    print("\nGROQ CONNECTION FAILED")

    print(type(error).__name__)
    print(str(error))

    raise
