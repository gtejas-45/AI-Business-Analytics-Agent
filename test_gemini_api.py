
from backend.agents.llm_client import (
    test_llm_connection,
    MODEL_NAME
)


print("\n========== GEMINI API TEST ==========")

print("Selected model:", MODEL_NAME)

response = test_llm_connection()

print("\nGemini Response:")

print(response)

print("\nGemini API connection successful!")
