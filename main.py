#!/usr/bin/env python3
import duckdb
from duckdb import DuckDBPyConnection
import polars as pl
from tqdm import tqdm
import os
from dotenv import load_dotenv


def main():
    # Load environment variables from .env file
    load_dotenv()

    # Connect to database
    connection = duckdb.connect("/home/ryan/work/gforce/Projects/Pipeline/file.duckdb")

    # Get PostgreSQL credentials from environment variables
    pg_user = os.getenv("PGUSER", "postgres")
    pg_password = os.getenv("PGPASSWORD", "postgres")
    pg_host = os.getenv("PGHOST", "localhost")
    pg_port = os.getenv("PGPORT", "5432")
    pg_database = os.getenv("PGDATABASE", "postgres")

    # Example usage:
    batch_upload_data(connection, pg_user, pg_host, pg_password, pg_port, pg_database, "inventory")


def batch_upload_data(
    connection: DuckDBPyConnection,
    user: str,
    host: str,
    password: str,
    port: str,
    database: str,
    table_name,
):
    """
    Table Name is shared between duckdb and postgres
    Creates Database if needed
    """
    # Define batch size
    batch_size = 5  # Adjust based on your memory capacity and data size

    # Step 2: Query data in batches
    # Example query, modify with your actual table and condition
    query = "SELECT * FROM inventory"

    # Initialize an offset for pagination
    offset = 0
    batch_number = 1

    conn_uri_base = make_conn_string(user, password, host, port, "postgres")
    conn_uri = make_conn_string(user, password, host, port, database)
    create_database_if_not_exists(conn_uri_base, "delme")

    # Get the number of rows with SELECT COUNT(1) FROM table_name
    # TODO swap this for polars and drop the pandas dep
    num_rows = connection.execute("SELECT COUNT(1) FROM inventory").pl().limit().item()

    # Process data with progress bar
    with tqdm(total=num_rows, desc="Uploading data") as pbar:
        while True:
            # Fetch batch from DuckDB
            batch_query = f"{query} LIMIT {batch_size} OFFSET {offset}"
            df = connection.execute(batch_query).pl()

            # Break loop if no more data
            if len(df) == 0:
                break

            # Print the DataFrame
            print(df)

            # Create the Database if it doesn't exist

            # df.write_database(table_name="invento
            # conn)
            df.write_database(table_name, connection=conn_uri)

            # Update offset, batch number, and progress bar
            offset += batch_size
            batch_number += 1
            pbar.update(min(batch_size, len(df)))

    # Clean up
    connection.close()

def create_table_if_not_exists(conn_string: str, table_name: str, schema: str = None) -> bool:
    """
    Check if a table exists and create it if it doesn't.

    Args:
        conn_string: PostgreSQL connection string to connect to the server
        table_name: Name of the table to check/create
        schema: Schema name (default is public)

    Returns:
        True if the table was created, False if it already existed
    """
    import psycopg2
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

    schema = schema or "public"
    
    try:
        # Connect to the database
        conn = psycopg2.connect(conn_string)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        # Check if table exists
        cursor.execute(
            "SELECT 1 FROM information_schema.tables "
            "WHERE table_schema = %s AND table_name = %s",
            (schema, table_name)
        )
        exists = cursor.fetchone() is not None

        if not exists:
            # Create the table with a basic schema
            # This should be customized based on your actual data structure
            cursor.execute(f"""
                CREATE TABLE {schema}.{table_name} (
                    id SERIAL PRIMARY KEY,
                    name VARCHAR(255) NOT NULL,
                    quantity INTEGER,
                    price DECIMAL(10, 2),
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            print(f"Table '{schema}.{table_name}' created successfully")
            cursor.close()
            conn.close()
            return True
        else:
            print(f"Table '{schema}.{table_name}' already exists")
            cursor.close()
            conn.close()
            return False

    except Exception as e:
        print(f"Error creating table: {e}")
        return False

def create_database_if_not_exists(conn_string: str, database_name: str) -> bool:
    """
    Check if a database exists and create it if it doesn't.

    Args:
        conn_string: PostgreSQL connection string to connect to the server
        database_name: Name of the database to check/create

    Returns:
        True if the database was created, False if it already existed
    """
    import psycopg2
    from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT

    # Extract connection parameters without the database
    parts = conn_string.split("/")
    base_conn_string = "/".join(parts[:-1]) + "/postgres"

    try:
        # Connect to the default postgres database
        conn = psycopg2.connect(base_conn_string)
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cursor = conn.cursor()

        # Check if database exists
        cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database_name,))
        exists = cursor.fetchone() is not None

        if not exists:
            # Create the database
            cursor.execute(f"CREATE DATABASE {database_name}")
            print(f"Database '{database_name}' created successfully")
            cursor.close()
            conn.close()
            return True
        else:
            print(f"Database '{database_name}' already exists")
            cursor.close()
            conn.close()
            return False

    except Exception as e:
        print(f"Error creating database: {e}")
        return False


def make_conn_string(
    user: str, password: str, host: str, port: str, database: str
) -> str:
    """
    Create a PostgreSQL connection string.

    Args:
        user: Database username
        password: Database password
        host: Database server hostname or IP
        port: Database server port
        database: Database name

    Returns:
        PostgreSQL connection string
    """
    return f"postgresql://{user}:{password}@{host}:{port}/{database}"


if __name__ == "__main__":
    main()
