# DuckDB to PostgreSQL Data Uploader

A command-line utility for efficiently transferring data from DuckDB databases to PostgreSQL in configurable batches.

## Features

- Automatic database creation if the target doesn't exist
- Automatic table creation with matching schema
- Configurable batch sizes for efficient memory usage
- Progress bar showing upload status
- Handles large datasets efficiently

## Installation

### Prerequisites

- Python 3.8+
- DuckDB
- PostgreSQL server
- Required Python packages (see below)

### Setup

1. Clone this repository:
   ```bash
   git clone <repository-url>
   cd <repository-directory>
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
   
   Or if you're using Poetry:
   ```bash
   poetry install
   ```

3. Create a `.env` file with your PostgreSQL password:
   ```
   PGPASSWORD=your_password_here
   ```

## Usage

Basic usage:

```bash
python main.py /path/to/your/database.duckdb
```

### Command-line Options

```
Options:
  -u, --user TEXT       PostgreSQL username [default: postgres]
  -h, --host TEXT       PostgreSQL host [default: localhost]
  -p, --port TEXT       PostgreSQL port [default: 5432]
  -d, --database TEXT   PostgreSQL database name [default: __duckdb_upload]
  -t, --table TEXT      Table name (shared between DuckDB and PostgreSQL) [default: inventory]
  -b, --batch-size INTEGER  Batch size for data upload [default: 100000]
  --help                Show this message and exit.
```

### Examples

Upload data with custom settings:

```bash
python main.py /path/to/database.duckdb --user myuser --host db.example.com --database analytics --table customers --batch-size 50000
```

## How It Works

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
