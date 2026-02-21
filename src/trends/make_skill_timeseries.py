import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)

    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    # Join postings + skills and count per day
    con.execute("""
    CREATE OR REPLACE TABLE mart.skill_daily_counts AS
    SELECT
        p.posted_date,
        s.skill_name,
        COUNT(DISTINCT p.job_id) AS job_postings
    FROM processed.postings_clean p
    JOIN processed.job_skills_clean s
      ON p.job_id = s.job_id
    GROUP BY 1, 2
    ORDER BY 1, 2;
    """)

    # Print a small sample + total range
    meta = con.execute("""
        SELECT MIN(posted_date), MAX(posted_date), COUNT(*) 
        FROM mart.skill_daily_counts;
    """).fetchone()

    top = con.execute("""
        SELECT skill_name, SUM(job_postings) AS total_postings
        FROM mart.skill_daily_counts
        GROUP BY 1
        ORDER BY 2 DESC
        LIMIT 10;
    """).fetchall()

    print("\nmart.skill_daily_counts created ✅")
    print("Date range:", meta[0], "to", meta[1])
    print("Rows:", f"{meta[2]:,}")

    print("\nTop skills overall (by postings):")
    for name, total in top:
        print(f"- {name}: {total:,}")

    con.close()

if __name__ == "__main__":
    main()