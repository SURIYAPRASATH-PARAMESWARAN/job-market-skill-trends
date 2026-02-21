import duckdb
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt

DB_PATH = "db/jobintel.duckdb"

@st.cache_data
def load_table(query: str) -> pd.DataFrame:
    con = duckdb.connect(DB_PATH)
    df = con.execute(query).df()
    con.close()
    return df

st.set_page_config(page_title="Job Skill Trends", layout="wide")
st.title("Job Market Intelligence — Skill Trends")

# 1) Rising / Falling tables
scores = load_table("""
SELECT *
FROM mart.skill_rising_score_v4
ORDER BY rising_score DESC;
""")

col1, col2 = st.columns(2)

with col1:
    st.subheader("Top Rising Skills")
    st.dataframe(scores.head(10), use_container_width=True)

with col2:
    st.subheader("Top Falling Skills")
    # show the most negative deltas only (real falling)
    falling = scores.sort_values("rising_score", ascending=True)
    st.dataframe(falling.head(10), use_container_width=True)

st.divider()

# 2) Skill trend line
st.subheader("Skill Trend Over Time")

skill_list = load_table("SELECT DISTINCT skill_name FROM mart.skill_daily_share_v4 ORDER BY 1;")["skill_name"].tolist()
skill = st.selectbox("Pick a skill", skill_list, index=0)

ts = load_table(f"""
SELECT posted_date, share
FROM mart.skill_daily_share_v4
WHERE skill_name = '{skill}'
ORDER BY posted_date;
""")

fig = plt.figure()
plt.plot(pd.to_datetime(ts["posted_date"]), ts["share"])
plt.xlabel("Date")
plt.ylabel("Share of postings")
plt.title(f"{skill} — daily share")
st.pyplot(fig)