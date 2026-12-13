
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# --------------------------------------------------
# 1. LOAD PROJECT ENVIRONMENT VARIABLES
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent

load_dotenv(PROJECT_ROOT / ".env")

API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)


# --------------------------------------------------
# 2. VALIDATE CONFIGURATION
# --------------------------------------------------

print("\n========== GROQ CONNECTION TEST ==========")

if not API_KEY:
    raise ValueError(
        "GROQ_API_KEY is missing from the project .env file."
    )

print("Provider: Groq")
print("Selected model:", MODEL_NAME)


# --------------------------------------------------
# 3. INITIALIZE GROQ MODEL
# --------------------------------------------------

llm = ChatGroq(
    model=MODEL_NAME,
    api_key=API_KEY,
    max_retries=1,
    timeout=30
)


# --------------------------------------------------
# 4. SEND A TEST QUESTION
# --------------------------------------------------

question = """
You are an AI Business Analyst.

Explain the difference between revenue and profit
using a simple business example.
Keep your answer within 100 words.
"""

print("\nSending test question...")

try:

    response = llm.invoke(question)

    print("\n========== MODEL RESPONSE ==========")

    if isinstance(response.content, str):
        print(response.content)
    else:
        print(response.content)

    print("\n========== TOKEN USAGE ==========")

    usage = response.usage_metadata

    print(usage if usage else "Usage information unavailable")

    print("\nGROQ CONNECTION TEST PASSED")

except Exception as error:

    print("\nGROQ CONNECTION TEST FAILED")

    print("Error type:", type(error).__name__)
    print("Error:", str(error))

    raise
