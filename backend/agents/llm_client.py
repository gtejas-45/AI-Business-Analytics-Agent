
import os

from pathlib import Path
from dotenv import load_dotenv

from langchain_groq import ChatGroq


# =====================================
# 1. FIND PROJECT ROOT
# =====================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]


# =====================================
# 2. LOAD ENVIRONMENT VARIABLES
# =====================================

load_dotenv(PROJECT_ROOT / ".env")


# =====================================
# 3. READ GROQ CONFIGURATION
# =====================================

LLM_PROVIDER = os.getenv(
    "LLM_PROVIDER",
    "groq"
).lower()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

MODEL_NAME = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-120b"
)


# =====================================
# 4. VALIDATE CONFIGURATION
# =====================================

if LLM_PROVIDER != "groq":
    raise ValueError(
        "Unsupported LLM provider. "
        "Currently configured for Groq only."
    )

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY is missing. "
        "Check your project root .env file."
    )


# =====================================
# 5. INITIALIZE GROQ MODEL
# =====================================

llm = ChatGroq(
    model=MODEL_NAME,
    api_key=GROQ_API_KEY,
    max_retries=1,
    timeout=30
)


# =====================================
# 6. TEST LLM CONNECTION
# =====================================

def test_llm_connection():

    response = llm.invoke(
        "Explain business analytics in two sentences."
    )

    return response.content
