import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)
    con.execute("CREATE SCHEMA IF NOT EXISTS processed;")

    # Make a clean skill table with readable names
    con.execute("""
    CREATE OR REPLACE TABLE processed.job_skills_clean AS
    SELECT
        js.job_id,
        js.skill_abr,
        ms.skill_name
    FROM raw.jobs_job_skills js
    LEFT JOIN raw.map_skills ms
      ON js.skill_abr = ms.skill_abr
    WHERE js.job_id IS NOT NULL
      AND js.skill_abr IS NOT NULL;
    """)

    # quick sanity check
    stats = con.execute("""
        SELECT
          COUNT(*) AS rows,
          COUNT(DISTINCT job_id) AS jobs_with_skills,
          COUNT(DISTINCT skill_abr) AS unique_skill_abr,
          SUM(CASE WHEN skill_name IS NULL THEN 1 ELSE 0 END) AS missing_skill_name
        FROM processed.job_skills_clean;
    """).fetchone()

    print("\nprocessed.job_skills_clean created ✅")
    print("Rows:", f"{stats[0]:,}")
    print("Jobs with skills:", f"{stats[1]:,}")
    print("Unique skill codes:", f"{stats[2]:,}")
    print("Missing skill_name:", f"{stats[3]:,}")

    con.close()

if __name__ == "__main__":
    main()