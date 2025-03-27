# DuckDB to PostgreSQL Data Uploader

A CLI for transferring data from DuckDB to PostgreSQL in batches.

The workflow is to load data from CSV's into Duckdb, clean the data and then puch it up to the database.

## Features

- Automatic database creation if the target doesn't exist
- Automatic table creation with matching schema
- Configurable batch sizes for memory sake
- Progress bar

## Installation

### Prerequisites

- Python 3.8+
- DuckDB
- PostgreSQL server


## Usage

1. Clone this repository:

2. Create a `.env` file with your PostgreSQL password:
   ```
   PGPASSWORD=your_password_here
   ```

3. Basic usage:

To upload data from `/path/to/your/database.duckdb` into `posgresql:://postgres:pgpassword@localhost:5432/my_new_pg_db` use the following command:


```bash
PGPASSWORD=pgpassword                         \
    uv run --                                 \
        python main.py                        \
            /path/to/your/database.duckdb     \
            -u postgres                       \
            -h localhost                      \
            -p 5432                           \
            -d my_new_pg_db                   \
            -a pg_table                       \
            -t my_duckdb_table                \
            -b 1000
```

### Command-line Options

```
Options:
  -u, --user TEXT              PostgreSQL username [default: postgres]
  -h, --host TEXT              PostgreSQL host [default: localhost]
  -p, --port TEXT              PostgreSQL port [default: 5432]
  -d, --database TEXT          PostgreSQL database name [default: __duckdb_upload]
  -t, --duckdb-table TEXT      DuckDB Table name  [default: inventory]
  -a, --pg-table TEXT          Postgres Table name  [default: inventory]
  -b, --batch-size INTEGER     Batch size for data upload [default: 100000]
  --help                       Show this message and exit.
```

## Overview

1. Connects to the source DuckDB database
2. Creates the target PostgreSQL database if it doesn't exist
3. Creates the target table with a matching schema if it doesn't exist
4. Transfers data in batches with progress reporting
5. Handles large datasets efficiently by using pagination

## Notes

- The password is read from the `PGPASSWORD` environment variable
- The table structure is copied from DuckDB to PostgreSQL
- Only data is transferred (constraints, triggers, etc. are not copied)
- The tool is designed for bulk data transfer, not for synchronization
