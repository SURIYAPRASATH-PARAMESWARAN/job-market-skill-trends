import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)
    con.execute("CREATE SCHEMA IF NOT EXISTS mart;")

    # Denominator: total jobs per day
    con.execute("""
    CREATE OR REPLACE TABLE mart.daily_job_postings AS
    SELECT posted_date, COUNT(DISTINCT job_id) AS total_jobs
    FROM processed.postings_clean
    GROUP BY 1
    ORDER BY 1;
    """)

    # Distinct skills
    con.execute("""
    CREATE OR REPLACE TABLE mart.skills AS
    SELECT DISTINCT skill_name
    FROM processed.job_skills_clean
    ORDER BY 1;
    """)

    # Full grid: every day x every skill
    con.execute("""
    CREATE OR REPLACE TABLE mart.skill_day_grid AS
    SELECT d.posted_date, s.skill_name, d.total_jobs
    FROM mart.daily_job_postings d
    CROSS JOIN mart.skills s;
    """)

    # Join counts onto the grid, fill missing with 0
    con.execute("""
    CREATE OR REPLACE TABLE mart.skill_daily_share_v4 AS
    SELECT
        g.posted_date,
        g.skill_name,
        COALESCE(c.job_postings, 0) AS job_postings,
        g.total_jobs,
        (COALESCE(c.job_postings, 0) * 1.0) / NULLIF(g.total_jobs, 0) AS share
    FROM mart.skill_day_grid g
    LEFT JOIN mart.skill_daily_counts c
      ON g.posted_date = c.posted_date
     AND g.skill_name = c.skill_name
    ORDER BY 1, 2;
    """)

    # sanity: share should never be > 1
    max_share = con.execute("SELECT MAX(share) FROM mart.skill_daily_share_v4;").fetchone()[0]
    print("\nMax share (should be <= 1):", max_share)

    # bounds
    min_date, max_date = con.execute("""
        SELECT MIN(posted_date), MAX(posted_date)
        FROM mart.skill_daily_share_v4;
    """).fetchone()

    # score using averages across ALL 7 days (now missing days are zeros ✅)
    con.execute(f"""
    CREATE OR REPLACE TABLE mart.skill_rising_score_v4 AS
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
        FROM mart.skill_daily_share_v4 x
        CROSS JOIN bounds b
        GROUP BY 1
    )
    SELECT
        skill_name,
        share_w1,
        share_w4,
        (share_w4 - share_w1) AS delta_share,
        (avg_posts_w4 - avg_posts_w1) AS delta_posts,
        (share_w4 - share_w1) * 10000 + (avg_posts_w4 - avg_posts_w1) AS rising_score
    FROM agg
    ORDER BY rising_score DESC;
    """)

    top = con.execute("""
        SELECT skill_name, share_w1, share_w4, delta_share, delta_posts, rising_score
        FROM mart.skill_rising_score_v4
        ORDER BY rising_score DESC
        LIMIT 10;
    """).fetchall()

    bottom = con.execute("""
        SELECT skill_name, share_w1, share_w4, delta_share, delta_posts, rising_score
        FROM mart.skill_rising_score_v4
        ORDER BY rising_score ASC
        LIMIT 10;
    """).fetchall()

    print("\nmart.skill_rising_score_v4 created ✅")
    print("\nTop 10 rising skills (filled zeros):")
    for r in top:
        print(r)

    print("\nTop 10 falling skills (filled zeros):")
    for r in bottom:
        print(r)

    con.close()

if __name__ == "__main__":
    main()