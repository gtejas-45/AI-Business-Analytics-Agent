
from sqlglot import parse, exp

from sqlalchemy import text

from fastapi.encoders import jsonable_encoder

from backend.database.connection import engine


ALLOWED_TABLES = {
    "datasets",
    "analysis_history"
}

MAX_QUERY_LENGTH = 5000
MAX_RESULT_ROWS = 1000


def validate_sql_query(query):

    if not query or not query.strip():

        raise ValueError("SQL query cannot be empty.")

    if len(query) > MAX_QUERY_LENGTH:

        raise ValueError("SQL query is too long.")

    try:

        statements = [
            statement
            for statement in parse(query, read="postgres")
            if statement is not None
        ]

    except Exception:

        raise ValueError("Invalid SQL syntax.")

    if len(statements) != 1:

        raise ValueError(
            "Only one SQL statement is allowed."
        )

    statement = statements[0]

    # Only SELECT statements are allowed
    if not isinstance(statement, exp.Select):

        raise ValueError(
            "Only SELECT queries are allowed."
        )

    # Restrict queries to known application tables
    referenced_tables = {
        table.name.lower()
        for table in statement.find_all(exp.Table)
    }

    invalid_tables = referenced_tables - ALLOWED_TABLES

    if invalid_tables:

        raise ValueError(
            "Access to these tables is not allowed: "
            + ", ".join(sorted(invalid_tables))
        )

    # Reject unrecognized or arbitrary SQL functions
    if any(
        True
        for _ in statement.find_all(exp.Anonymous)
    ):

        raise ValueError(
            "Custom SQL functions are not allowed."
        )

    return query


def execute_read_only_query(query, db=None):

    validated_query = validate_sql_query(query)

    # Open a separate read-only database transaction
    with engine.connect() as connection:

        with connection.begin():

            connection.exec_driver_sql(
                "SET TRANSACTION READ ONLY"
            )

            connection.exec_driver_sql(
                "SET LOCAL statement_timeout = '5000ms'"
            )

            result = connection.execute(
                text(validated_query)
            )

            rows = result.mappings().fetchmany(
                MAX_RESULT_ROWS + 1
            )

            if len(rows) > MAX_RESULT_ROWS:

                raise ValueError(
                    "Query returned too many rows. "
                    "Limit your query to 1000 rows."
                )

            output = [
                dict(row)
                for row in rows
            ]

            return jsonable_encoder(output)
