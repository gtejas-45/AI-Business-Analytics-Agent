"""
Shared Groq LLM Client & Safe Fallback Invocation Wrapper.

Provides:
- `llm`: Shared ChatGroq instance configured from `.env`.
- `invoke_llm_safe`: Wrapper that invokes Groq, optionally parses JSON responses,
  and gracefully detects rate-limit / quota / network errors so callers can
  automatically fall back to deterministic rule-based engines without failing.
"""

import json
import os
import re
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from langchain_groq import ChatGroq


# =====================================
# 1. FIND PROJECT ROOT & LOAD ENV
# =====================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env")


# =====================================
# 2. READ GROQ CONFIGURATION
# =====================================

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "groq").lower()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


# =====================================
# 3. VALIDATE CONFIGURATION
# =====================================

if LLM_PROVIDER != "groq":
    raise ValueError(
        "Unsupported LLM provider. Currently configured for Groq only."
    )

if not GROQ_API_KEY:
    raise ValueError(
        "GROQ_API_KEY is missing. Check your project root .env file."
    )


# =====================================
# 4. INITIALIZE GROQ MODEL
# =====================================

llm = ChatGroq(
    model=MODEL_NAME,
    api_key=GROQ_API_KEY,
    max_retries=1,
    timeout=30,
)


# =====================================
# 5. RATE-LIMIT & FALLBACK HELPERS
# =====================================

def is_rate_limit_or_quota_error(error: Exception) -> bool:
    """Detect whether an exception indicates a Groq rate limit, quota exhaustion, or transient outage."""
    msg = str(error).lower()
    indicators = [
        "429",
        "rate limit",
        "rate_limit",
        "ratelimit",
        "tokens per minute",
        "requests per minute",
        "quota",
        "limit exceeded",
        "too many requests",
        "capacity",
        "timeout",
        "timed out",
        "service unavailable",
        "503",
    ]
    return any(token in msg for token in indicators)


def _extract_text_content(content: Any) -> str:
    """Normalize LangChain message content (string or structured list) to plain text."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and item.get("text"):
                parts.append(str(item["text"]))
            elif isinstance(item, str):
                parts.append(item)
        return "\n".join(parts)
    return str(content or "")


def _parse_json_from_llm(raw_text: str) -> Any:
    """Extract and parse a JSON object or array from an LLM reply, stripping Markdown fences if present."""
    cleaned = raw_text.strip()
    # Remove optional ```json ... ``` code fences
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Attempt to locate the outermost JSON object or array in mixed text
        match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", cleaned)
        if match:
            return json.loads(match.group(1))
        raise


def invoke_llm_safe(
    messages_or_prompt: Any,
    expect_json: bool = False,
) -> tuple[bool, Any, dict]:
    """
    Safely invoke the Groq LLM with automatic error classification.

    Returns:
        (success, parsed_content, meta)
        - On success: (True, text_or_json, {"mode": "groq_ai", "model": MODEL_NAME})
        - On error/limit: (False, None, {"mode": "default_fallback", "rate_limited": bool, "reason": str})
    """
    try:
        response = llm.invoke(messages_or_prompt)
        raw_text = _extract_text_content(getattr(response, "content", response))
        if expect_json:
            parsed = _parse_json_from_llm(raw_text)
            return True, parsed, {"mode": "groq_ai", "model": MODEL_NAME}
        return True, raw_text, {"mode": "groq_ai", "model": MODEL_NAME}
    except Exception as exc:
        rate_limited = is_rate_limit_or_quota_error(exc)
        reason = (
            "Groq API rate/token limit exceeded — switched automatically to built-in default engine."
            if rate_limited
            else f"Groq AI unavailable ({str(exc)[:140]}) — switched automatically to built-in default engine."
        )
        return False, None, {
            "mode": "default_fallback",
            "model": MODEL_NAME,
            "rate_limited": rate_limited,
            "reason": reason,
        }


# =====================================
# 6. TEST LLM CONNECTION
# =====================================

def test_llm_connection():
    """Verify Groq connectivity with a short prompt."""
    response = llm.invoke("Explain business analytics in two sentences.")
    return response.content
