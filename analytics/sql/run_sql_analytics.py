"""
run_sql_analytics.py
--------------------
Executes all SQL analytics queries against the CampusPulse Star Schema and saves outputs.
"""

import os
import sqlite3
import pandas as pd


def run_all_queries():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(base_dir, ".."))
    db_path = os.path.join(project_root, "data", "campus_pulse_warehouse.db")
    output_dir = os.path.join(base_dir, "outputs")
    os.makedirs(output_dir, exist_ok=True)

    conn = sqlite3.connect(db_path)

    query_files = [
        "01_kpi_overview_and_volume_trends.sql",
        "02_resolution_time_percentiles.sql",
        "03_sla_breach_factors_and_workload.sql",
        "04_location_and_temporal_hotspots.sql",
        "05_coordinator_efficiency_and_rankings.sql",
        "06_complaint_lifecycle_funnel.sql",
    ]

    print(f"Connecting to database at {db_path}...")
    for qf in query_files:
        filepath = os.path.join(base_dir, qf)
        with open(filepath, "r", encoding="utf-8") as f:
            query = f.read()

        print("\n=======================================================")
        print(f"EXECUTING: {qf}")
        print("=======================================================")
        df = pd.read_sql_query(query, conn)
        print(df.to_string(index=False))

        base_name = os.path.splitext(qf)[0]
        csv_out = os.path.join(output_dir, f"{base_name}.csv")
        df.to_csv(csv_out, index=False)

    conn.close()
    print("\nAll CampusPulse SQL analytics queries executed and exported successfully.")


if __name__ == "__main__":
    run_all_queries()
