
from sqlalchemy import text

from backend.database.connection import engine, init_db


print("\n========== DATABASE CONNECTION TEST ==========")

try:
    # Create application tables if they do not exist.
    init_db()

    # Test a simple database query.
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT 1")
        )

        print("Database test result:", result.scalar())

    print("DATABASE CONNECTION SUCCESSFUL")

except Exception as error:
    print("DATABASE CONNECTION FAILED")
    print(type(error).__name__, str(error))
    raise
