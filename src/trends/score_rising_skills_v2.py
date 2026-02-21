import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    # Build daily totals so we can compute skill share per day
    con.execute("""
    CREATE OR REPLACE TABLE mart.daily_totals AS
    SELECT posted_date, SUM(job_postings) AS total_postings
    FROM mart.skill_daily_counts
    GROUP BY 1;
    """)

    # Skill share per day
    con.execute("""
    CREATE OR REPLACE TABLE mart.skill_daily_share AS
    SELECT
        s.posted_date,
        s.skill_name,
        s.job_postings,
        t.total_postings,
        (s.job_postings * 1.0) / NULLIF(t.total_postings, 0) AS share
    FROM mart.skill_daily_counts s
    JOIN mart.daily_totals t USING (posted_date);
    """)

    # Date bounds
    min_date, max_date = con.execute("""
        SELECT MIN(posted_date), MAX(posted_date)
        FROM mart.skill_daily_share;
    """).fetchone()

    # Week windows
    con.execute(f"""
    CREATE OR REPLACE TABLE mart.skill_rising_score_v2 AS
    WITH bounds AS (
        SELECT
            DATE '{min_date}' AS min_date,
            DATE '{max_date}' AS max_date,
            DATE '{min_date}' + INTERVAL 6 DAY AS week1_end,
            DATE '{max_date}' - INTERVAL 6 DAY AS week4_start
    ),
    agg AS (
        SELECT
            x.skill_name,
            AVG(CASE WHEN x.posted_date BETWEEN b.min_date AND b.week1_end THEN x.share END) AS share_w1,
            AVG(CASE WHEN x.posted_date BETWEEN b.week4_start AND b.max_date THEN x.share END) AS share_w4,
            AVG(CASE WHEN x.posted_date BETWEEN b.min_date AND b.week1_end THEN x.job_postings END) AS avg_posts_w1,
            AVG(CASE WHEN x.posted_date BETWEEN b.week4_start AND b.max_date THEN x.job_postings END) AS avg_posts_w4
        FROM mart.skill_daily_share x
        CROSS JOIN bounds b
        GROUP BY 1
    )
    SELECT
        skill_name,
        share_w1,
        share_w4,
        (share_w4 - share_w1) AS delta_share,
        (avg_posts_w4 - avg_posts_w1) AS delta_posts,
        -- rising score: prioritize share change, tie-break by posting change
        (share_w4 - share_w1) * 10000 + (avg_posts_w4 - avg_posts_w1) AS rising_score
    FROM agg
    ORDER BY rising_score DESC;
    """)

    top = con.execute("""
        SELECT skill_name, share_w1, share_w4, delta_share, delta_posts, rising_score
        FROM mart.skill_rising_score_v2
        ORDER BY rising_score DESC
        LIMIT 10;
    """).fetchall()

    bottom = con.execute("""
        SELECT skill_name, share_w1, share_w4, delta_share, delta_posts, rising_score
        FROM mart.skill_rising_score_v2
        ORDER BY rising_score ASC
        LIMIT 10;
    """).fetchall()

    print("\nmart.skill_rising_score_v2 created ✅")
    print("\nTop 10 rising skills (share-based):")
    for r in top:
        print(r)

    print("\nTop 10 falling skills (share-based):")
    for r in bottom:
        print(r)

    con.close()

if __name__ == "__main__":
    main()