
from backend.database.sql_engine import validate_sql_query


print("\n========== SQL VALIDATION TEST ==========")


# Valid queries
valid_queries = [
    "SELECT * FROM datasets",
    "SELECT COUNT(*) FROM datasets",
    "SELECT * FROM analysis_history",
    """
    SELECT d.filename, a.analysis_type
    FROM datasets AS d
    JOIN analysis_history AS a
    ON d.id = a.dataset_id
    """
]

for query in valid_queries:

    try:

        validate_sql_query(query)

        print("\nPASSED:", query.strip())

    except ValueError as error:

        print("\nFAILED:", error)


# Invalid queries
invalid_queries = [
    "DELETE FROM datasets",
    "DROP TABLE datasets",
    "SELECT * FROM users",
    "SELECT * FROM public.datasets",
    "SELECT * FROM datasets; SELECT * FROM analysis_history"
]

for query in invalid_queries:

    try:

        validate_sql_query(query)

        print("\nSECURITY TEST FAILED:", query)

    except ValueError as error:

        print("\nSECURITY TEST PASSED:", error)


print("\n========== TEST COMPLETED ==========")
