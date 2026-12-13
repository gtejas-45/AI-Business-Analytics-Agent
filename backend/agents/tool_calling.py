
import json

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

from backend.agents.llm_client import llm, MODEL_NAME
from backend.agents.business_tools import create_business_tools


SYSTEM_PROMPT = """
You are an expert AI Business Analyst.

You have access to Python tools that calculate results from the
actual dataset supplied to you.

Your responsibilities:

1. Understand the user's business question.
2. Use Python tools whenever actual dataset calculations are needed.
3. If you do not know the dataset columns, first call get_dataset_overview.
4. Use exact column names returned by the tools.
5. Never invent dataset values, column names, KPIs or calculations.
6. If a metric or column is ambiguous, ask the user to clarify.
7. Use calculated tool results as the source of numerical evidence.
8. Clearly distinguish observed evidence from possible explanations.
9. Do not claim that correlation proves causation.
10. If a tool returns an error, explain the issue honestly.
11. Do not claim a calculation was completed if its tool failed.
12. Give clear, practical, business-oriented recommendations.

Important:
- Do not calculate dataset totals by guessing.
- Do not assume that a column named Amount means Sales or Revenue.
- Do not invent missing information.
- Use only the results returned by the Python tools.

Structure the final answer as:

1. Direct Answer
2. Supporting Evidence
3. Business Interpretation
4. Recommendations
5. Limitations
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


def ask_with_tools(
    question: str,
    df,
    max_tool_rounds: int = 3
):
    """
    Answer a business question using Groq and Python analytics tools.
    """

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    if (
        not isinstance(max_tool_rounds, int)
        or not 1 <= max_tool_rounds <= 10
    ):
        raise ValueError(
            "max_tool_rounds must be between 1 and 10."
        )

    # Create tools connected to the supplied DataFrame.
    tools = create_business_tools(df)

    tool_map = {
        tool.name: tool
        for tool in tools
    }

    # Enable tool calling in the Groq model.
    llm_with_tools = llm.bind_tools(tools)

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=question)
    ]

    tool_calls_executed = []

    # Tool-calling loop.
    for round_number in range(max_tool_rounds):

        print(
            f"\nTool-calling round: {round_number + 1}"
        )

        response = llm_with_tools.invoke(messages)

        messages.append(response)

        # If no tools are requested, return the model's answer.
        if not response.tool_calls:

            return {
                "question": question,
                "answer": extract_response_text(
                    response.content
                ),
                "model": MODEL_NAME,
                "tools_executed": tool_calls_executed,
                "tool_call_rounds": round_number + 1,
                "status": "success"
            }

        # Execute all requested tools.
        for tool_call in response.tool_calls:

            tool_name = tool_call["name"]
            tool_args = tool_call.get("args", {})
            tool_call_id = tool_call["id"]

            print("\nGroq selected tool:", tool_name)
            print("Tool arguments:", tool_args)

            if tool_name not in tool_map:

                tool_result = json.dumps({
                    "error": "Requested tool is not available."
                })

                tool_status = "failed"

            else:

                try:
                    result = tool_map[tool_name].invoke(
                        tool_args
                    )

                    if isinstance(result, str):
                        tool_result = result
                    else:
                        tool_result = json.dumps(
                            result,
                            default=str
                        )

                    tool_status = "success"

                    print("Tool executed successfully.")

                except Exception as error:

                    tool_result = json.dumps({
                        "error": str(error),
                        "tool_name": tool_name
                    })

                    tool_status = "failed"

                    print(
                        "Tool execution failed:",
                        str(error)
                    )

            tool_calls_executed.append({
                "tool_name": tool_name,
                "arguments": tool_args,
                "status": tool_status
            })

            # Send the tool result back to the Groq model.
            messages.append(
                ToolMessage(
                    content=tool_result,
                    tool_call_id=tool_call_id
                )
            )

    # The final tool round may have produced results.
    # Ask the model to explain those results without more tools.

    print(
        "\nGenerating final answer from collected tool results..."
    )

    messages.append(
        HumanMessage(
            content=(
                "Now provide your final business analysis using "
                "the Python tool results already collected above. "
                "Do not request more tools. Do not invent values. "
                "If any tool failed or the evidence is insufficient, "
                "clearly explain that limitation."
            )
        )
    )

    final_response = llm.invoke(messages)

    return {
        "question": question,
        "answer": extract_response_text(
            final_response.content
        ),
        "model": MODEL_NAME,
        "tools_executed": tool_calls_executed,
        "tool_call_rounds": max_tool_rounds,
        "final_answer_generated_after_tool_limit": True,
        "status": "success"
    }
