# Job Market Intelligence Pipeline — Skill Trends

An end-to-end data pipeline that analyzes job postings to identify **rising and falling skills over time**, with interactive dashboards for exploration.

This project focuses on **trend detection**, not just static analysis — answering questions like:
- Which skills are gaining momentum?
- Which skills are declining?
- How do trends differ by job role?

---

## Problem
Job market data is noisy and high-volume.  
Static counts of skills are misleading — what matters is **change over time**.

This project builds a reproducible pipeline to:
- Ingest raw job postings
- Normalize and map skills
- Track skill demand over time
- Rank skills by momentum
- Visualize trends interactively

---

## Data
Source: Kaggle LinkedIn Job Postings dataset  
- ~123k job postings  
- ~4 weeks of data (Mar–Apr 2024)  
- Structured skill taxonomy (35 standardized skills)

Raw data is stored untouched and processed incrementally.

---

## Pipeline Overview
1. **Ingest** raw CSVs into DuckDB  
2. **Normalize** postings and skills  
3. **Build time series** (daily skill demand)  
4. **Compute momentum scores** (rising vs falling skills)  
5. **Serve insights** via Streamlit dashboard  

All steps are reproducible and modular.

---

## Trend Methodology
- Skill demand is measured as **share of job postings per day**
- Trends compare early vs late windows in the dataset
- Missing days are handled explicitly (filled with zeros)
- Final score combines:
  - change in skill share
  - change in average daily postings

This avoids common pitfalls like inflated growth from sparse data.

---

## Dashboard
The Streamlit app provides:
- Top rising skills
- Top falling skills
- Skill-level trend visualization over time
- (Optional) filtering by job role

The dashboard is backed directly by DuckDB.

---

## Tech Stack
- Python
- DuckDB
- pandas
- Streamlit
- matplotlib

---

## Project Structure
src/
ingest/ # data loading & validation
normalize/ # role & text normalization
skills/ # skill processing
trends/ # time series & scoring
app/ # Streamlit dashboard
configs/ # role & skill mappings
data/ # raw & processed data
db/ # DuckDB database


---

## Notes
- Dataset covers a short time window (weekly trends)
- Designed to scale to longer time horizons
- Scraping and live updates intentionally excluded

---

## Next Steps
- Extend dataset with additional months
- Improve role classification
- Add monthly PDF snapshot reports