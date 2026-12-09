
from sqlalchemy import text

from backend.database.connection import engine, init_db


try:

    # Test the database connection
    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT version();")
        )

        print("PostgreSQL connection successful!")

        print(result.scalar())


    # Create database tables
    init_db()


except Exception as error:

    print("Database connection failed.")

    print(error)
