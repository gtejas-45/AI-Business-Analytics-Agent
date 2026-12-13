
from sqlglot import parse, exp

from sqlalchemy import text

from fastapi.encoders import jsonable_encoder

from backend.database.connection import engine


# ==========================================
# 1. SQL CONFIGURATION
# ==========================================

ALLOWED_TABLES = {
    "datasets",
    "analysis_history"
}

MAX_QUERY_LENGTH = 5000
MAX_RESULT_ROWS = 1000


# ==========================================
# 2. SQL VALIDATION
# ==========================================

def validate_sql_query(query):
    """
    Validate SQL before executing it.

    Only one SELECT query is allowed.
    Only approved application tables can be accessed.
    """

    # Check empty query
    if not query or not isinstance(query, str) or not query.strip():

        raise ValueError(
            "SQL query cannot be empty."
        )

    # Check query length
    if len(query) > MAX_QUERY_LENGTH:

        raise ValueError(
            "SQL query is too long."
        )

    # Parse PostgreSQL SQL
    try:

        statements = [
            statement
            for statement in parse(query, read="postgres")
            if statement is not None
        ]

    except Exception as error:

        raise ValueError(
            "Invalid SQL syntax."
        ) from error

    # Only one SQL statement is allowed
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

    # Find all referenced tables
    table_nodes = list(
        statement.find_all(exp.Table)
    )

    referenced_tables = {
        table.name.lower()
        for table in table_nodes
    }

    # Require at least one application table
    if not referenced_tables:

        raise ValueError(
            "Query must reference an allowed application table."
        )

    # Reject schema-qualified or catalog-qualified tables
    for table in table_nodes:

        if table.db or table.catalog:

            raise ValueError(
                "Schema-qualified table access is not allowed."
            )

    # Check whether referenced tables are permitted
    invalid_tables = referenced_tables - ALLOWED_TABLES

    if invalid_tables:

        raise ValueError(
            "Access to these tables is not allowed: "
            + ", ".join(sorted(invalid_tables))
        )

    # Reject arbitrary anonymous SQL functions
    if any(
        True
        for _ in statement.find_all(exp.Anonymous)
    ):

        raise ValueError(
            "Custom SQL functions are not allowed."
        )

    return query


# ==========================================
# 3. READ-ONLY SQL EXECUTION
# ==========================================

def execute_read_only_query(query, db=None):
    """
    Execute a validated SELECT query.

    Uses a read-only PostgreSQL transaction.
    Limits execution time and returned records.
    """

    # Validate SQL before execution
    validated_query = validate_sql_query(query)

    # Open a separate database connection
    with engine.connect() as connection:

        # Start a transaction
        with connection.begin():

            # Set transaction as read-only
            connection.exec_driver_sql(
                "SET TRANSACTION READ ONLY"
            )

            # Set maximum execution time to 5 seconds
            connection.exec_driver_sql(
                "SET LOCAL statement_timeout = '5000ms'"
            )

            # Execute validated SQL
            result = connection.execute(
                text(validated_query)
            )

            # Fetch maximum allowed rows + 1
            rows = result.mappings().fetchmany(
                MAX_RESULT_ROWS + 1
            )

            # Reject queries exceeding row limit
            if len(rows) > MAX_RESULT_ROWS:

                raise ValueError(
                    "Query returned too many rows. "
                    "Limit your query to 1000 rows."
                )

            # Convert results into JSON-compatible data
            output = [
                dict(row)
                for row in rows
            ]

            return jsonable_encoder(output)
