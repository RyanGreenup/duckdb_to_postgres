#!/usr/bin/env python3
import duckdb
from duckdb import DuckDBPyConnection
from pathlib import Path
from tqdm.auto import tqdm
import os
import typer
from typing import Any, Annotated
from dotenv import load_dotenv
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT


def main(
    db_path: Annotated[
        str, typer.Argument(help="Path to DuckDB database file")
    ] = "/tmp/data.duckdb",
    pg_user: Annotated[
        str, typer.Option("--user", "-u", help="PostgreSQL username")
    ] = "postgres",
    pg_host: Annotated[
        str, typer.Option("--host", "-h", help="PostgreSQL host")
    ] = "localhost",
    pg_port: Annotated[
        str, typer.Option("--port", "-p", help="PostgreSQL port")
    ] = "5432",
    pg_database: Annotated[
        str, typer.Option("--database", "-d", help="PostgreSQL database name")
    ] = "__duckdb_upload",
    duckdb_table_name: Annotated[
        str,
        typer.Option("--duckdb-table", "-t", help="DuckDB Table name"),
    ] = "inventory",
    pg_table_name: Annotated[
        str,
        typer.Option("--pg-table", "-a", help="Postgres Table name"),
    ] = "inventory",
    batch_size: Annotated[
        int, typer.Option("--batch-size", "-b", help="Batch size for data upload")
    ] = 100000,
):
    """
    # Batch upload data from DuckDB to PostgreSQL.

    ## Overview

    This tool transfers data from a DuckDB database to PostgreSQL in batches to
    efficiently handle large datasets. It automatically creates the target database
    and table if they don't exist, matching the schema from DuckDB.

    ## Authentication:

    - Username and connection details are provided as parameters
    - Password is read from the $PGPASSWORD environment variable

    ## The process

    1. Connects to the source DuckDB database
    2. Creates the target PostgreSQL database if needed
    3. Creates the target table with matching schema if needed
    4. Transfers data in configurable batches with progress reporting

    ## Note

    This will not handle
    """
    # Load environment variables from .env file
    _ = load_dotenv()

    # Connect to database
    connection = duckdb.connect(db_path)

    # Get PostgreSQL password from environment variable
    pg_password = os.getenv("PGPASSWORD", "postgres")

    # Execute batch upload
    batch_upload_data(
        connection,
        pg_user,
        pg_host,
        pg_password,
        pg_port,
        pg_database,
        duckdb_table_name,
        batch_size,
        pg_table_name,
    )


def process_batch(
    connection: DuckDBPyConnection,
    query: str,
    batch_size: int,
    offset: int,
    conn_uri: str,
    pg_table_name: str,
    pbar: Any,  # pyright: ignore [reportAny]
) -> tuple[int, bool]:
    """
    Process a single batch of data from DuckDB and upload to PostgreSQL.

    Args:
        connection: DuckDB connection
        query: SQL query to execute
        batch_size: Number of rows to fetch
        offset: Current offset for pagination
        conn_uri: PostgreSQL connection URI
        table_name: Target table name
        pbar: Progress bar object

    Returns:
        tuple: (new_offset, continue_processing)
    """
    # Fetch batch from DuckDB
    batch_query = f"{query} LIMIT {batch_size} OFFSET {offset}"
    df = connection.execute(batch_query).pl()

    # Check if we have data
    if len(df) == 0:
        return offset, False

    # Upload to PostgreSQL
    _num_affected_rows = df.write_database(
        pg_table_name, connection=conn_uri, if_table_exists="append"
    )

    # Update offset and progress bar
    new_offset = offset + batch_size
    _was_displayed = pbar.update(min(batch_size, len(df)))

    return new_offset, True


def batch_upload_data(
    connection: DuckDBPyConnection,
    user: str,
    host: str,
    password: str,
    port: str,
    database: str,
    duckdb_table_name: str,
    batch_size: int,
    pg_table_name: str,
):
    """
    Table Name is shared between duckdb and postgres
    Creates Database if needed
    """
    # Base Query
    query = f"SELECT * FROM {duckdb_table_name}"

    # Initialize an offset for pagination
    offset = 0
    batch_number = 1

    # Initialize the database if needed
    _ = create_database_if_not_exists(
        make_conn_string(user, password, host, port, "postgres"), database
    )

    # Initialize the Table if needed
    conn_uri = make_conn_string(user, password, host, port, database)
    _ = create_table_if_not_exists(
        conn_uri, duckdb_table_name, connection, pg_table_name
    )

    # Get the number of rows with SELECT COUNT(1) FROM table_name
    num_rows: int = (
        connection.execute(f"SELECT COUNT(1) FROM {duckdb_table_name}")
        .pl()
        .limit()
        .item()
    )

    # Process data with progress bar
    with tqdm(total=num_rows, desc="Uploading data") as pbar:
        continue_processing = True
        while continue_processing:
            offset, continue_processing = process_batch(
                connection,
                query,
                batch_size,
                offset,
                conn_uri,
                pg_table_name,
                pbar,
            )
            batch_number += 1

    # Clean up
    connection.close()


def create_table_if_not_exists(
    conn_string: str,
    duckdb_table_name: str,
    connection: DuckDBPyConnection,
    pg_table_name: str,
) -> None:
    """
    Create a table in PostgreSQL if it doesn't already exist.

    Uses the schema from the DuckDB table to create an identical
    table structure in PostgreSQL.

    Args:
        conn_string: PostgreSQL connection string
        table_name: Name of the table to create
        connection: DuckDB connection to get the schema from

    Returns:
        None
    """
    # Create an empty df for schema
    df = connection.execute(f"SELECT * FROM {duckdb_table_name} LIMIT 1").pl().limit(0)

    try:
        _ = df.limit(0).write_database(
            pg_table_name, connection=conn_string, if_table_exists="fail"
        )
    except Exception as e:
        print("Unable to create Table (perhaps it already exists?)")
        print(e)


def create_database_if_not_exists(conn_string: str, database_name: str) -> bool:
    """
    Check if a database exists and create it if it doesn't.

    Args:
        conn_string: PostgreSQL connection string to connect to the server
        database_name: Name of the database to check/create

    Returns:
        True if the database was created, False if it already existed
    """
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
    typer.run(main)
