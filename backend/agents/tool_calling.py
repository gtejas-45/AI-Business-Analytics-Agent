"""
Groq Tool-Calling Agent for Direct Dataset Q&A.

Connects Groq LLM to deterministic Python analytics tools bound to the user's
active DataFrame. Enforces strict dataset grounding and falls back automatically
to `answer_question_from_dataset` if Groq rate/token limits are exceeded.
"""

import json

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
    ToolMessage,
)

from backend.agents.business_tools import create_business_tools
from backend.agents.dataset_qa import answer_question_from_dataset
from backend.agents.llm_client import (
    MODEL_NAME,
    is_rate_limit_or_quota_error,
    llm,
)


SYSTEM_PROMPT = """
You are InsightForge AI, an expert Data & Business Analyst.

You must answer the user's question STRICTLY from the active dataset supplied to you,
using the Python analytics tools to compute exact numbers.

CRITICAL RULES:
1. Give a CLEAR, DIRECT ANSWER right at the top of your response using exact numbers from tool outputs.
2. Answer ONLY from the provided dataset. Never use external world knowledge or invent numbers, columns, or facts.
3. If the user's question asks about something NOT in the dataset (e.g., general trivia, or columns that do not exist),
   politely state that the active dataset does not contain that information and list the available columns.
4. Always use exact column names from the dataset schema provided to you.
5. Clearly distinguish calculated facts from recommendations or hypotheses.
6. Do not claim correlation proves causation.

Format your answer concisely as:
**Direct Answer**
(Clear 2-4 sentence answer directly answering the question with exact figures)

**Supporting Evidence**
(Bullet points of exact numbers/rankings returned by tools)

**Actionable Insights** (if relevant)
(Practical business next steps grounded in the numbers)
"""


def extract_response_text(content):
    """Convert an LLM response into readable text."""
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text_parts = []
        for item in content:
            if isinstance(item, dict):
                text_value = item.get("text")
                if text_value:
                    text_parts.append(str(text_value))
            else:
                text_parts.append(str(item))
        return "\n".join(text_parts)

    return str(content)


def _build_dataset_context_snippet(df) -> str:
    """Create a compact schema & 3-row sample snippet so Groq immediately knows column names."""
    cols_summary = [f"{col} ({dtype})" for col, dtype in df.dtypes.items()]
    sample_rows = df.head(3).to_dict(orient="records")
    return (
        f"Active Dataset: {df.shape[0]} rows x {df.shape[1]} columns.\n"
        f"Columns: {', '.join(cols_summary[:35])}\n"
        f"Sample rows: {json.dumps(sample_rows, default=str)[:900]}"
    )


def ask_with_tools(
    question: str,
    df,
    max_tool_rounds: int = 5,
):
    """
    Answer a business question using Groq and Python analytics tools,
    with automatic fallback to deterministic dataset Q&A if rate limits hit.
    """
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not isinstance(max_tool_rounds, int) or not 1 <= max_tool_rounds <= 10:
        raise ValueError("max_tool_rounds must be between 1 and 10.")

    tools = create_business_tools(df)
    tool_map = {tool.name: tool for tool in tools}
    llm_with_tools = llm.bind_tools(tools)

    schema_context = _build_dataset_context_snippet(df)
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"{schema_context}\n\nUser Question: {question}"),
    ]

    tool_calls_executed = []

    try:
        for round_number in range(max_tool_rounds):
            response = llm_with_tools.invoke(messages)
            messages.append(response)

            if not response.tool_calls:
                return {
                    "question": question,
                    "answer": extract_response_text(response.content),
                    "model": MODEL_NAME,
                    "mode": "groq_ai",
                    "tools_executed": tool_calls_executed,
                    "tool_call_rounds": round_number + 1,
                    "status": "success",
                }

            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call.get("args", {})
                tool_call_id = tool_call["id"]

                if tool_name not in tool_map:
                    tool_result = json.dumps({"error": "Requested tool is not available."})
                    tool_status = "failed"
                else:
                    try:
                        result = tool_map[tool_name].invoke(tool_args)
                        tool_result = result if isinstance(result, str) else json.dumps(result, default=str)
                        tool_status = "success"
                    except Exception as error:
                        tool_result = json.dumps({"error": str(error), "tool_name": tool_name})
                        tool_status = "failed"

                tool_calls_executed.append({
                    "tool_name": tool_name,
                    "arguments": tool_args,
                    "status": tool_status,
                })
                messages.append(ToolMessage(content=tool_result, tool_call_id=tool_call_id))

        messages.append(
            HumanMessage(
                content=(
                    "Provide your final concise, direct answer using ONLY the tool results collected above. "
                    "Do not call more tools and do not invent values."
                )
            )
        )
        final_response = llm.invoke(messages)
        return {
            "question": question,
            "answer": extract_response_text(final_response.content),
            "model": MODEL_NAME,
            "mode": "groq_ai",
            "tools_executed": tool_calls_executed,
            "tool_call_rounds": max_tool_rounds,
            "final_answer_generated_after_tool_limit": True,
            "status": "success",
        }

    except Exception as exc:
        # Automatic fallback to deterministic dataset Q&A engine on rate limits or API failure
        fallback = answer_question_from_dataset(question, df)
        reason = (
            "Groq API rate/token limit exceeded — answered using built-in dataset Q&A engine."
            if is_rate_limit_or_quota_error(exc)
            else f"Groq AI unavailable ({str(exc)[:120]}) — answered using built-in dataset Q&A engine."
        )
        return {
            "question": question,
            "answer": fallback["direct_answer"],
            "model": "default_dataset_qa",
            "mode": "default_fallback",
            "fallback_reason": reason,
            "tools_executed": tool_calls_executed,
            "status": "success",
        }
