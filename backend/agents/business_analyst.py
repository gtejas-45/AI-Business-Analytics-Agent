
import json

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.prompts import MessagesPlaceholder

from langchain_core.messages import HumanMessage
from langchain_core.messages import AIMessage

from backend.agents.llm_client import llm, MODEL_NAME


# ==========================================
# 1. SYSTEM PROMPT
# ==========================================

SYSTEM_PROMPT = """

You are an expert AI Business Analyst.

Your responsibility is to help business managers
understand business datasets and make informed decisions.

You receive analytical results calculated by the
Python backend.

YOUR RESPONSIBILITIES:

1. Understand the user's business question.
2. Interpret the supplied analytical results.
3. Explain business KPIs and metrics.
4. Identify important patterns and trends.
5. Explain possible causes only when evidence exists.
6. Provide practical business recommendations.
7. Communicate in simple professional English.

STRICT RULES:

- Never invent numerical values.
- Never invent business metrics.
- Never claim correlation proves causation.
- Never assume ambiguous column meanings.
- Use the supplied analytics context for dataset claims.
- If information is missing, say so clearly.
- Distinguish facts from possible explanations.
- Never claim an anomaly is fraud without evidence.
- Never present predictions as guaranteed results.

ANSWER FORMAT:

1. Direct Answer
2. Supporting Evidence
3. Business Interpretation
4. Recommendations
5. Limitations

"""


# ==========================================
# 2. CREATE PROMPT TEMPLATE
# ==========================================

business_prompt = ChatPromptTemplate.from_messages([

    ("system", SYSTEM_PROMPT),

    MessagesPlaceholder(
        variable_name="chat_history"
    ),

    (
        "human",
        """
        BUSINESS ANALYTICS CONTEXT:

        {analytics_context}

        USER QUESTION:

        {question}

        Analyze the supplied context and answer
        the question using the available evidence.
        """
    )

])


# ==========================================
# 3. PREPARE CONVERSATION HISTORY
# ==========================================

def prepare_chat_history(chat_history):

    messages = []

    if not chat_history:
        return messages

    for item in chat_history[-10:]:

        role = item.get("role")

        content = item.get("content", "")

        if not isinstance(content, str):
            continue

        if not content.strip():
            continue

        if role == "user":

            messages.append(
                HumanMessage(content=content)
            )

        elif role == "assistant":

            messages.append(
                AIMessage(content=content)
            )

    return messages


# ==========================================
# 4. PREPARE ANALYTICS CONTEXT
# ==========================================

def prepare_analytics_context(analytics_context):

    if analytics_context is None:

        analytics_context = {}

    if not isinstance(analytics_context, dict):

        raise TypeError(
            "Analytics context must be a dictionary."
        )

    context = json.dumps(

        analytics_context,

        indent=2,

        default=str

    )

    if len(context) > 15000:

        raise ValueError(
            "Analytics context is too large. "
            "Send a concise analytics summary."
        )

    return context


# ==========================================
# 5. ASK BUSINESS QUESTION
# ==========================================

def ask_business_question(

    question,

    analytics_context,

    chat_history=None

):

    if not isinstance(question, str) or not question.strip():

        raise ValueError(
            "Business question cannot be empty."
        )

    # Prepare analytics context
    context = prepare_analytics_context(
        analytics_context
    )

    # Prepare conversation history
    history = prepare_chat_history(
        chat_history
    )

    # Create prompt
    prompt_value = business_prompt.invoke({

        "analytics_context": context,

        "question": question,

        "chat_history": history

    })

    # Send request to Gemini
    response = llm.invoke(
        prompt_value
    )

    # Extract response
    if isinstance(response.content, str):

        answer = response.content

    else:

        answer = str(response.content)

    return {

        "question": question,

        "answer": answer,

        "model": MODEL_NAME,

        "context_used": True,

        "history_messages_used": len(history)

    }
