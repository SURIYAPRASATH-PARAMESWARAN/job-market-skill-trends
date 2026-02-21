import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    # 1) Correct denominator: total job postings per day
    con.execute("""
    CREATE OR REPLACE TABLE mart.daily_job_postings AS
    SELECT
        posted_date,
        COUNT(DISTINCT job_id) AS total_jobs
    FROM processed.postings_clean
    GROUP BY 1
    ORDER BY 1;
    """)

    # 2) Skill share per day = jobs mentioning skill / total jobs that day
    con.execute("""
    CREATE OR REPLACE TABLE mart.skill_daily_share_v3 AS
    SELECT
        s.posted_date,
        s.skill_name,
        s.job_postings,
        d.total_jobs,
        (s.job_postings * 1.0) / NULLIF(d.total_jobs, 0) AS share
    FROM mart.skill_daily_counts s
    JOIN mart.daily_job_postings d
      ON s.posted_date = d.posted_date
    ORDER BY 1, 2;
    """)

    # sanity check: share should never be > 1
    max_share = con.execute("""
        SELECT MAX(share) FROM mart.skill_daily_share_v3;
    """).fetchone()[0]
    print("\nMax share (should be <= 1):", max_share)

    # 3) Get date bounds
    min_date, max_date = con.execute("""
        SELECT MIN(posted_date), MAX(posted_date)
        FROM mart.skill_daily_share_v3;
    """).fetchone()

    # 4) Compare first 7 days vs last 7 days (use COALESCE to avoid NULLs)
    con.execute(f"""
    CREATE OR REPLACE TABLE mart.skill_rising_score_v3 AS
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
            COALESCE(AVG(CASE WHEN x.posted_date BETWEEN b.min_date AND b.week1_end THEN x.share END), 0) AS share_w1,
            COALESCE(AVG(CASE WHEN x.posted_date BETWEEN b.week4_start AND b.max_date THEN x.share END), 0) AS share_w4,
            COALESCE(AVG(CASE WHEN x.posted_date BETWEEN b.min_date AND b.week1_end THEN x.job_postings END), 0) AS avg_posts_w1,
            COALESCE(AVG(CASE WHEN x.posted_date BETWEEN b.week4_start AND b.max_date THEN x.job_postings END), 0) AS avg_posts_w4
        FROM mart.skill_daily_share_v3 x
        CROSS JOIN bounds b
        GROUP BY 1
    )
    SELECT
        skill_name,
        share_w1,
        share_w4,
        (share_w4 - share_w1) AS delta_share,
        (avg_posts_w4 - avg_posts_w1) AS delta_posts,
        -- Score: prioritize share change, tie-break by posting change
        (share_w4 - share_w1) * 10000 + (avg_posts_w4 - avg_posts_w1) AS rising_score
    FROM agg
    ORDER BY rising_score DESC;
    """)

    # 5) Print top/bottom
    top = con.execute("""
        SELECT skill_name, share_w1, share_w4, delta_share, delta_posts, rising_score
        FROM mart.skill_rising_score_v3
        ORDER BY rising_score DESC
        LIMIT 10;
    """).fetchall()

    bottom = con.execute("""
        SELECT skill_name, share_w1, share_w4, delta_share, delta_posts, rising_score
        FROM mart.skill_rising_score_v3
        ORDER BY rising_score ASC
        LIMIT 10;
    """).fetchall()

    print("\nmart.skill_rising_score_v3 created ✅")
    print("\nTop 10 rising skills (proper share):")
    for r in top:
        print(r)

    print("\nTop 10 falling skills (proper share):")
    for r in bottom:
        print(r)

    con.close()

if __name__ == "__main__":
    main()