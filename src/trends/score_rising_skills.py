import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    # Get date bounds
    min_date, max_date = con.execute("""
        SELECT MIN(posted_date), MAX(posted_date)
        FROM mart.skill_daily_counts;
    """).fetchone()

    # DuckDB date math: add days using INTERVAL
    con.execute(f"""
    CREATE OR REPLACE TABLE mart.skill_rising_score AS
    WITH bounds AS (
        SELECT
            DATE '{min_date}' AS min_date,
            DATE '{max_date}' AS max_date,
            DATE '{min_date}' + INTERVAL 6 DAY AS week1_end,
            DATE '{max_date}' - INTERVAL 6 DAY AS week4_start
    ),
    agg AS (
        SELECT
            s.skill_name,
            SUM(CASE WHEN s.posted_date BETWEEN b.min_date AND b.week1_end
                     THEN s.job_postings ELSE 0 END) AS start_week_total,
            SUM(CASE WHEN s.posted_date BETWEEN b.week4_start AND b.max_date
                     THEN s.job_postings ELSE 0 END) AS end_week_total
        FROM mart.skill_daily_counts s
        CROSS JOIN bounds b
        GROUP BY 1
    )
    SELECT
        skill_name,
        start_week_total,
        end_week_total,
        (end_week_total - start_week_total) AS momentum,
        CASE
            WHEN start_week_total = 0 THEN NULL
            ELSE (end_week_total - start_week_total) * 1.0 / start_week_total
        END AS growth_pct,
        -- simple score: momentum + growth (scaled)
        (end_week_total - start_week_total) + 1000 * COALESCE(
            CASE WHEN start_week_total = 0 THEN NULL
                 ELSE (end_week_total - start_week_total) * 1.0 / start_week_total
            END, 0
        ) AS rising_score
    FROM agg
    ORDER BY rising_score DESC;
    """)

    top = con.execute("""
        SELECT skill_name, start_week_total, end_week_total, momentum, growth_pct, rising_score
        FROM mart.skill_rising_score
        ORDER BY rising_score DESC
        LIMIT 10;
    """).fetchall()

    bottom = con.execute("""
        SELECT skill_name, start_week_total, end_week_total, momentum, growth_pct, rising_score
        FROM mart.skill_rising_score
        ORDER BY rising_score ASC
        LIMIT 10;
    """).fetchall()

    print("\nmart.skill_rising_score created ✅")
    print("\nTop 10 rising skills (week1 vs week4):")
    for r in top:
        print(r)

    print("\nTop 10 falling skills (week1 vs week4):")
    for r in bottom:
        print(r)

    con.close()

if __name__ == "__main__":
    main()