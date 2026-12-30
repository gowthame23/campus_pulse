# CampusPulse complaint analytics (synthetic data)

All data here is made up: 50,000 fake complaints across 5 fake colleges in 2024. I planted known patterns in it (which departments run late, messy rows to clean) and checked that the analysis finds them. The numbers show that the method works, not facts about a real college.

- What was planted: [data/GROUND_TRUTH.md](data/GROUND_TRUTH.md)
- What the analysis found: [reports/FINDINGS.md](reports/FINDINGS.md)
- Charts in one page: [dashboard/index.html](dashboard/index.html)
- Power BI and Tableau notes: [dashboard/POWERBI_TABLEAU_INSTRUCTIONS.md](dashboard/POWERBI_TABLEAU_INSTRUCTIONS.md)

## Run it

From this folder, with Python 3.12:

```powershell
pip install -r requirements.txt
python scripts/generate_synthetic_campus_data.py
python scripts/build_star_schema.py
python sql/run_sql_analytics.py
python notebooks/run_campuspulse_analytics.py
python scripts/render_docs.py
```

| Step | What it does |
|---|---|
| `generate_synthetic_campus_data.py` | Makes the fake complaints, one SQLite file per college, and logs the planted messy rows in `data/dirty_data_manifest.json` |
| `build_star_schema.py` | Builds the reporting tables in `data/campus_pulse_warehouse.db` and the CSVs in `dashboard/bi_exports/` |
| `run_sql_analytics.py` | Runs the 6 SQL queries in `sql/` and saves the results in `sql/outputs/` |
| `run_campuspulse_analytics.py` | Trains the "will this complaint be late?" models (train Jan to Sep, test Oct to Dec) and writes the charts, `dashboard/index.html` and `reports/metrics.json` |
| `render_docs.py` | Fills `reports/FINDINGS.md` from `metrics.json`, so no number is typed by hand |

The 3 notebooks in `notebooks/` are already run. To rebuild one, delete it, run `python notebooks/generate_campuspulse_notebooks.py`, then run it with `jupyter nbconvert --execute --inplace`.
