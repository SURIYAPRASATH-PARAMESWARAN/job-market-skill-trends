import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)
    con.execute("CREATE SCHEMA IF NOT EXISTS processed;")

    # Build a clean postings table
    con.execute("""
    CREATE OR REPLACE TABLE processed.postings_clean AS
    SELECT
        job_id,
        company_id,
        company_name,
        title,
        description,
        location,
        formatted_work_type AS work_type,
        formatted_experience_level AS experience_level,

        -- Correct: listed_time is milliseconds
        to_timestamp(listed_time / 1000.0) AS posted_at,

        -- Date for grouping (monthly trends, weekly trends, etc.)
        CAST(to_timestamp(listed_time / 1000.0) AS DATE) AS posted_date

    FROM raw.postings
    WHERE listed_time IS NOT NULL;
    """)

    # Print min/max dates so you know it's sane
    min_max = con.execute("""
        SELECT MIN(posted_date), MAX(posted_date), COUNT(*) 
        FROM processed.postings_clean;
    """).fetchone()

    print("\nprocessed.postings_clean created ✅")
    print("Min date:", min_max[0])
    print("Max date:", min_max[1])
    print("Rows:", f"{min_max[2]:,}")

    con.close()

if __name__ == "__main__":
    main()