
import json
import re

from langchain_core.messages import SystemMessage, HumanMessage

from backend.agents.llm_client import llm, MODEL_NAME
from backend.database.sql_engine import (
    validate_sql_query,
    execute_read_only_query
)


SQL_SYSTEM_PROMPT = """
You are an expert PostgreSQL SQL developer.

Your task is to convert the user's natural-language question
into one safe PostgreSQL SELECT query.

DATABASE SCHEMA:

Table: datasets

Columns:
- id: VARCHAR(36), primary key
- filename: VARCHAR(255)
- file_path: VARCHAR(1000)
- cleaned_file_path: VARCHAR(1000), nullable
- row_count: INTEGER
- column_count: INTEGER
- created_at: TIMESTAMP

Table: analysis_history

Columns:
- id: INTEGER, primary key
- dataset_id: VARCHAR(36), foreign key to datasets.id
- analysis_type: VARCHAR(50)
- result: JSON
- created_at: TIMESTAMP

RULES:

1. Generate PostgreSQL SELECT queries only.
2. Use only the two tables listed above.
3. Use only the exact column names listed above.
4. Never generate INSERT, UPDATE, DELETE, DROP, ALTER,
   CREATE, TRUNCATE or other modification statements.
5. Never access system tables or other database schemas.
6. Do not generate multiple SQL statements.
7. Use JOIN when information from both tables is required.
8. Use COUNT, SUM, AVG, MIN and MAX when appropriate.
9. For queries returning records, include LIMIT 100.
10. Do not invent columns or tables.
11. Return only SQL. No explanation or Markdown code fences.

If the question cannot be answered using this schema,
return exactly:

UNSUPPORTED QUESTION
"""


def extract_sql(text):
    """Extract SQL from the model response."""

    if not isinstance(text, str):
        raise ValueError("The model did not return text.")

    text = text.strip()

    if text == "UNSUPPORTED QUESTION":
        raise ValueError(
            "This question cannot be answered using the available database tables."
        )

    # Remove Markdown code fences if the model includes them.
    text = re.sub(
        r"^```(?:sql)?\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\s*```$",
        "",
        text
    )

    return text.strip()


def generate_sql(question):
    """Generate SQL using the shared Groq LLM."""

    response = llm.invoke([
        SystemMessage(content=SQL_SYSTEM_PROMPT),
        HumanMessage(
            content=f"Generate SQL for this question:\n{question}"
        )
    ])

    return extract_sql(response.content)


def explain_sql_results(question, sql_query, query_results):
    """Explain actual PostgreSQL results using Groq."""

    results_text = json.dumps(
        query_results,
        indent=2,
        default=str
    )

    system_prompt = """
    You are an expert business database analyst.

    Explain the supplied PostgreSQL query results in simple English.

    Rules:
    1. Use only the supplied query results.
    2. Never invent records or numerical values.
    3. If the result is empty, clearly say no matching records were found.
    4. Do not claim that an operation was performed on the database.
    5. Explain the result directly and clearly.
    """

    response = llm.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(
            content=f"""
            USER QUESTION:
            {question}

            EXECUTED SQL:
            {sql_query}

            ACTUAL DATABASE RESULTS:
            {results_text}

            Explain these results.
            """
        )
    ])

    return response.content


def run_sql_agent(question):
    """Generate, validate, execute and explain a SQL query."""

    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question cannot be empty.")

    # Step 1: Generate SQL.
    print("\nGenerating SQL using Groq...")

    sql_query = generate_sql(question)

    print("\nGenerated SQL:")
    print(sql_query)

    # Step 2: Validate SQL before execution.
    print("\nValidating SQL query...")

    validated_query = validate_sql_query(sql_query)

    print("SQL validation successful.")

    # Step 3: Execute read-only SQL.
    print("\nExecuting SQL against PostgreSQL...")

    query_results = execute_read_only_query(
        validated_query
    )

    print("SQL execution successful.")

    # Step 4: Explain the actual results.
    print("\nGenerating result explanation...")

    explanation = explain_sql_results(
        question,
        validated_query,
        query_results
    )

    return {
        "question": question,
        "generated_sql": validated_query,
        "query_results": query_results,
        "answer": explanation,
        "model": MODEL_NAME,
        "status": "success"
    }
