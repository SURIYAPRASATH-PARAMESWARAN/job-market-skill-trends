import duckdb
import yaml
import re

DB_PATH = "db/jobintel.duckdb"

def main():
    con = duckdb.connect(DB_PATH)

    with open("configs/roles_map.yaml") as f:
        role_map = yaml.safe_load(f)

    con.execute("ALTER TABLE processed.postings_clean ADD COLUMN IF NOT EXISTS role VARCHAR;")

    # Default role
    con.execute("UPDATE processed.postings_clean SET role = 'other';")

    for role, keywords in role_map.items():
        pattern = "|".join(re.escape(k) for k in keywords)
        con.execute(f"""
            UPDATE processed.postings_clean
            SET role = '{role}'
            WHERE LOWER(title) ~ '{pattern}';
        """)

    print("Roles assigned ✅")
    con.close()

if __name__ == "__main__":
    main()