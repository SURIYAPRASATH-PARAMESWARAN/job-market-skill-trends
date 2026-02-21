import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)

    # Find week1 range we used
    min_date, max_date = con.execute("""
        SELECT MIN(posted_date), MAX(posted_date)
        FROM mart.skill_daily_share_v4;
    """).fetchone()

    week1_end = con.execute(f"SELECT DATE '{min_date}' + INTERVAL 6 DAY;").fetchone()[0]

    print("Week1:", min_date, "to", week1_end)

    # Show daily shares for the suspicious skills
    rows = con.execute(f"""
        SELECT posted_date, skill_name, job_postings, total_jobs, share
        FROM mart.skill_daily_share_v4
        WHERE skill_name IN ('Management', 'Manufacturing')
          AND posted_date BETWEEN DATE '{min_date}' AND DATE '{week1_end}'
        ORDER BY posted_date, skill_name;
    """).fetchall()

    for r in rows:
        print(r)

    con.close()

if __name__ == "__main__":
    main()