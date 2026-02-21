from pathlib import Path
import duckdb

RAW = Path("data/raw")
DB_PATH = Path("db/jobintel.duckdb")

def main():
    con = duckdb.connect(str(DB_PATH))
    con.execute("CREATE SCHEMA IF NOT EXISTS raw;")

    # Main postings
    con.execute(f"""
        CREATE OR REPLACE TABLE raw.postings AS
        SELECT * FROM read_csv_auto('{RAW / "postings.csv"}', ignore_errors=true);
    """)

    # Optional: if folders exist, load them too
    companies_dir = RAW / "companies"
    if companies_dir.exists():
        for f in companies_dir.glob("*.csv"):
            name = f"companies_{f.stem}".replace("-", "_")
            con.execute(f"""
                CREATE OR REPLACE TABLE raw.{name} AS
                SELECT * FROM read_csv_auto('{f}', ignore_errors=true);
            """)

    jobs_dir = RAW / "jobs"
    if jobs_dir.exists():
        for f in jobs_dir.glob("*.csv"):
            name = f"jobs_{f.stem}".replace("-", "_")
            con.execute(f"""
                CREATE OR REPLACE TABLE raw.{name} AS
                SELECT * FROM read_csv_auto('{f}', ignore_errors=true);
            """)

    mappings_dir = RAW / "mappings"
    if mappings_dir.exists():
        for f in mappings_dir.glob("*.csv"):
            name = f"map_{f.stem}".replace("-", "_")
            con.execute(f"""
                CREATE OR REPLACE TABLE raw.{name} AS
                SELECT * FROM read_csv_auto('{f}', ignore_errors=true);
            """)

    # Print what we loaded (so you SEE it worked)
    tables = con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema='raw'
        ORDER BY 1;
    """).fetchall()

    print("\nLoaded tables into DuckDB (schema: raw):")
    for t in tables:
        print("-", t[0])

    con.close()

if __name__ == "__main__":
    main()