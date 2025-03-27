run:
    echo "Set variables in .env"
    uv run main.py /tmp/data.duckdb -b 5

symlink:
    ln -s ~/work/gforce/Projects/Pipeline/file.duckdb /tmp/data.duckdb
