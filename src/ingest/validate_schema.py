import duckdb

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)

    print("\nRow counts:")
    for (t,) in con.execute("""
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema='raw'
        ORDER BY 1;
    """).fetchall():
        n = con.execute(f"SELECT COUNT(*) FROM raw.{t}").fetchone()[0]
        print(f"{t:30s} {n:,}")

    print("\nSample columns from raw.postings:")
    cols = con.execute("DESCRIBE raw.postings").fetchall()
    for c in cols[:25]:
        print(c)

    con.close()

if __name__ == "__main__":
    main()