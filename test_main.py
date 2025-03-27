import pytest
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from main import create_database_if_not_exists

TEST_DB_NAME = "__python_test_create_database_if_needed"
CONN_STRING = "postgresql://postgres:postgres@localhost:5432/postgres"

def drop_database_if_exists(conn_string, database_name):
    """Helper function to drop a database if it exists"""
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
        
        if exists:
            # Terminate any existing connections to the database
            cursor.execute(
                f"""
                SELECT pg_terminate_backend(pg_stat_activity.pid)
                FROM pg_stat_activity
                WHERE pg_stat_activity.datname = '{database_name}'
                AND pid <> pg_backend_pid()
                """
            )
            
            # Drop the database
            cursor.execute(f"DROP DATABASE {database_name}")
            print(f"Database '{database_name}' dropped successfully")
        
        cursor.close()
        conn.close()
        return True
    except Exception as e:
        print(f"Error dropping database: {e}")
        return False

def check_database_exists(conn_string, database_name):
    """Helper function to check if a database exists"""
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
        
        cursor.close()
        conn.close()
        return exists
    except Exception as e:
        print(f"Error checking database: {e}")
        return False

@pytest.fixture(scope="function")
def clean_test_db():
    """Fixture to ensure the test database doesn't exist before and after the test"""
    # Clean up before test
    drop_database_if_exists(CONN_STRING, TEST_DB_NAME)
    
    # Run the test
    yield
    
    # Clean up after test
    drop_database_if_exists(CONN_STRING, TEST_DB_NAME)

def test_create_database_if_not_exists(clean_test_db):
    """Test creating a database that doesn't exist"""
    # Verify the database doesn't exist
    assert not check_database_exists(CONN_STRING, TEST_DB_NAME)
    
    # Create the database
    result = create_database_if_not_exists(CONN_STRING, TEST_DB_NAME)
    
    # Verify the database was created
    assert result is True
    assert check_database_exists(CONN_STRING, TEST_DB_NAME)
    
    # Try to create it again (should return False since it already exists)
    result = create_database_if_not_exists(CONN_STRING, TEST_DB_NAME)
    assert result is False
