run:
    echo "Set variables in .env"
    uv run main.py /tmp/data.duckdb -b 5 -d __duckdb_upload

symlink:
    ln -s ~/work/gforce/Projects/Pipeline/file.duckdb /tmp/data.duckdb

psql:
    PGPASSWORD=postgres psql -h localhost -U postgres -d postgres
