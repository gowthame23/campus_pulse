"""
Write the 3 CampusPulse analytics notebooks (cleaning, KPIs, model).

An already-run notebook is kept as is. Delete it first to rebuild it, then run it
with nbconvert so the outputs are filled in.
"""

import json
from pathlib import Path


def make_notebook(cells):
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "language": "python",
                "name": "python3",
            },
            "language_info": {"name": "python", "version": "3.14.2"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def md(source: str):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.strip().split("\n")],
    }


def code(source: str):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in source.strip().split("\n")],
    }


def build_all():
    nb_dir = Path(__file__).resolve().parent

    # NOTEBOOK 1: Campus Data Cleaning & Star Schema
    nb1_cells = [
        md(
            "# 01. Data cleaning and the warehouse\n\n> **Synthetic data.** Made up on purpose to test the analysis.\n\nThis notebook looks at 50,000 made-up complaints from 5 colleges (2024). The generator adds four kinds of mistakes on purpose: missing locations, dates in the wrong order, missing priorities and unknown coordinators. Here I count them, show how each one is handled, and check the warehouse tables."
        ),
        md(
            "### 1. How many rows does each warehouse table have?"
        ),
        code("""import sqlite3
import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt

conn = sqlite3.connect('../data/campus_pulse_warehouse.db')
with open('../reports/metrics.json') as f:
    metrics = json.load(f)

tables = ['dim_date', 'dim_time', 'dim_priority', 'dim_location', 'dim_department', 'dim_coordinator', 'dim_category', 'fact_complaints', 'fact_status_transitions']
counts = {tbl: conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0] for tbl in tables}
counts_df = pd.DataFrame(list(counts.items()), columns=['Warehouse Table', 'Row Count'])
print(counts_df.to_string(index=False))
print(f"\\nTotal Complaints Tracked: {metrics['dataset']['total_complaints']:,}")"""),
        md(
            "> **Finding:** 50,000 complaint rows from 5 colleges, plus the dimension tables and a log of every status change."
        ),
        md(
            "### 2. How many complaints have no location?"
        ),
        code("""missing_locs = metrics['data_quality']['missing_locations_cleaned']
total_records = metrics['dataset']['total_complaints']
print(f"Complaints with no location: {missing_locs:,} ({missing_locs/total_records*100:.2f}%)")
print("Handling: the row is kept and the location is labelled 'Unassigned Location'.")"""),
        md(
            "> **Finding:** 781 complaints (1.56%) have no location. They stay in the data as 'Unassigned Location'."
        ),
        md(
            "### 3. How many complaints were \"resolved\" before they were created?"
        ),
        code("""inverted = metrics['data_quality']['inverted_timestamps_cleaned']
print(f"Resolved before created: {inverted:,} ({inverted/total_records*100:.2f}%)")
print("Handling: the repair time for these rows is left blank, so no repair time is negative.")"""),
        md(
            "> **Finding:** 339 rows (planted on purpose) have the dates in the wrong order. Their repair time is left blank."
        ),
        md(
            "### 4. How many complaints have no priority?"
        ),
        code("""null_pri = metrics['data_quality']['null_priorities_imputed']
print(f"Complaints with no priority: {null_pri:,} ({null_pri/total_records*100:.2f}%)")
print("Handling: kept as their own 'Unassigned' group, with the same 48h deadline as Medium.")"""),
        md(
            "> **Finding:** 983 complaints have no priority. They form an 'Unassigned' group with a 48h deadline (same as Medium)."
        ),
        md(
            "### 5. How many complaints point to a coordinator who doesn't exist?"
        ),
        code("""orphans = metrics['data_quality']['orphaned_coordinators_flagged']
print(f"Unknown coordinator: {orphans:,} ({orphans/total_records*100:.2f}%)")
print("Handling: counted and kept; these rows have no coordinator in the analysis.")"""),
        md(
            "> **Finding:** 501 complaints point to a coordinator ID that doesn't exist. They are counted and kept, with no coordinator."
        ),
        md(
            "### 6. Does every complaint have a deadline?"
        ),
        code("""null_sla = conn.execute("SELECT COUNT(*) FROM fact_complaints WHERE sla_deadline IS NULL").fetchone()[0]
print(f"Complaints with no deadline: {null_sla}")
assert null_sla == 0, "Found a complaint with no deadline"
print("OK: every complaint has a deadline")"""),
        md(
            "> **Finding:** Every complaint has a deadline. It comes from the priority: Critical 4h, High 24h, Medium 48h, Low 72h, Unassigned 48h."
        ),
        md(
            "### 7. How are complaints split across the 5 colleges?"
        ),
        code("""inst_df = pd.read_sql_query(\"\"\"
    SELECT institute_id, COUNT(*) as complaint_count, 
           ROUND(AVG(is_breached) * 100, 2) as breach_rate_pct
    FROM fact_complaints
    GROUP BY institute_id
    ORDER BY complaint_count DESC
\"\"\", conn)
print(inst_df.to_string(index=False))"""),
        md(
            "> **Finding:** Each college's data is kept separate. INST_1 is the largest (22,000 complaints, 28.45% late)."
        ),
        md("### 8. Summary"),
        code("""dq_summary = pd.DataFrame([
    {"Problem": "No location", "Rows": metrics['data_quality']['missing_locations_cleaned'], "Handling": "labelled 'Unassigned Location'"},
    {"Problem": "Resolved before created", "Rows": metrics['data_quality']['inverted_timestamps_cleaned'], "Handling": "repair time left blank"},
    {"Problem": "No priority", "Rows": metrics['data_quality']['null_priorities_imputed'], "Handling": "own 'Unassigned' group (48h)"},
    {"Problem": "Unknown coordinator", "Rows": metrics['data_quality']['orphaned_coordinators_flagged'], "Handling": "counted, kept"},
    {"Problem": "No deadline", "Rows": null_sla, "Handling": "none found"}
])
print(dq_summary.to_string(index=False))
conn.close()"""),
        md(
            "> **Conclusion (synthetic data):** every planted mistake is found and counted, each has a clear rule for how it is handled, and every complaint has a deadline."
        ),
    ]
    create_notebook(nb1_cells, nb_dir / "01_campus_data_cleaning_and_star_schema.ipynb")

    # NOTEBOOK 2: Operational KPIs & Workload Analytics
    nb2_cells = [
        md(
            "# 02. Deadlines, repair times and workload\n\n> **Synthetic data.** Made up on purpose to test the analysis.\n\nHow many complaints miss their deadline, how long repairs take, which departments and places are slow, whether busy coordinators are late more often, and where complaints stop moving."
        ),
        md(
            "### 1. How many complaints miss their deadline?"
        ),
        code("""import sqlite3
import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt

conn = sqlite3.connect('../data/campus_pulse_warehouse.db')
with open('../reports/metrics.json') as f:
    metrics = json.load(f)

total_records = metrics['dataset']['total_complaints']
overall_breach = metrics['dataset']['overall_breach_rate_pct']
reopens = metrics['dataset']['reopen_count_total']
escalations = metrics['dataset']['escalated_count_total']

print(f"Total Complaints:        {total_records:,}")
print(f"Overall SLA Breach Rate: {overall_breach:.2f}%")
print(f"Reopened Complaints:     {reopens:,} ({reopens/total_records*100:.2f}%)")
print(f"Escalated Incidents:     {escalations:,} ({escalations/total_records*100:.2f}%)")"""),
        md(
            "> **Finding:** 27.80% of complaints miss their deadline. 10.52% are reopened by the student and 11.33% are escalated."
        ),
        md(
            "### 2. How long do repairs take?"
        ),
        code("""res = metrics['resolution_times']
print(f"Mean Resolution Duration:   {res['mean_hours']:.1f} hours")
print(f"Median Resolution Duration: {res['median_hours']:.1f} hours")
print(f"P90 Resolution Duration:    {res['p90_hours']:.1f} hours")
print(f"Skewness (Mean / Median):   {res['mean_hours']/res['median_hours']:.2f}x")"""),
        md(
            "> **Finding:** Most repairs are quick (median 11.3 hours), but the slowest 10% take more than 36.7 hours. That is why the average (18.9h) is well above the median."
        ),
        md(
            "### 3. Which departments miss deadlines most?"
        ),
        code("""dept_breach = metrics['department_breach_rates_pct']
dept_df = pd.DataFrame(list(dept_breach.items()), columns=['Department', 'Breach_Rate_%']).sort_values('Breach_Rate_%', ascending=False)
print(dept_df.to_string(index=False))

fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(dept_df['Department'][::-1], dept_df['Breach_Rate_%'][::-1], color='#ef4444')
ax.axvline(overall_breach, color='#3b82f6', linestyle='--', label=f'Campus Mean ({overall_breach}%)')
ax.set_title('SLA Breach Rate by Operating Department (%)')
ax.set_xlabel('Breach Rate (%)')
ax.legend()
plt.tight_layout()
plt.show()"""),
        md(
            "> **Finding:** Civil Infrastructure & Carpentry misses 67.52% of deadlines, about 2.4x the overall rate. This is the slow department I planted (typical repair 48h)."
        ),
        md("### 4. Does priority matter?"),
        code("""pri_df = pd.read_sql_query(\"\"\"
    SELECT p.priority_name, COUNT(*) as volume,
           ROUND(AVG(c.is_breached) * 100, 2) as breach_rate_pct,
           ROUND(AVG(c.resolution_duration_hours), 1) as avg_duration_hours
    FROM fact_complaints c
    JOIN dim_priority p ON c.priority_key = p.priority_key
    GROUP BY p.priority_name
    ORDER BY volume DESC
\"\"\", conn)
print(pri_df.to_string(index=False))"""),
        md(
            "> **Finding:** Critical complaints miss their deadline 93% of the time. Repairs take about the same time whatever the priority (18 to 19 hours on average), so a 4-hour deadline is almost never met. High is close to the overall rate; Medium and Low are lower."
        ),
        md(
            "### 5. Which places get the most complaints?"
        ),
        code("""loc_df = pd.read_sql_query(\"\"\"
    SELECT l.location_name, l.location_type, COUNT(*) as issue_count,
           ROUND(AVG(c.is_breached) * 100, 2) as breach_rate_pct
    FROM fact_complaints c
    JOIN dim_location l ON c.location_key = l.location_key
    GROUP BY l.location_name
    HAVING issue_count > 500
    ORDER BY issue_count DESC
    LIMIT 8
\"\"\", conn)
print(loc_df.to_string(index=False))"""),
        md(
            "> **Finding:** The busiest places are academic buildings (Engineering Block A has the most). Late rates are close everywhere (about 25% to 30%), so the place matters much less than the department or the priority."
        ),
        md(
            "### 6. Are busy coordinators late more often?"
        ),
        code("""workload_df = pd.read_sql_query(\"\"\"
    SELECT coordinator_key, COUNT(*) as assigned_tickets,
           ROUND(AVG(is_breached) * 100, 2) as breach_rate_pct
    FROM fact_complaints
    GROUP BY coordinator_key
    HAVING assigned_tickets > 200
\"\"\", conn)
r_workload = workload_df['assigned_tickets'].corr(workload_df['breach_rate_pct'])
print(f"Coordinators Evaluated: {len(workload_df)}")
print(f"Workload vs Breach Rate Correlation (r): {r_workload:.4f}")"""),
        md(
            "> **Finding:** No. The link is weak and slightly negative (r = -0.14 over 54 coordinators). Here, being late depends on the department and the priority, not on how many tickets a coordinator has."
        ),
        md(
            "### 7. Where do complaints stop moving?"
        ),
        code("""funnel = metrics['funnel']
stages = ['Stage 1: Raised', 'Stage 2: Going On (Assigned)', 'Stage 3: Fixed (Resolved)', 'Stage 4: Closed']
counts = [funnel['stage_1_raised'], funnel['stage_2_going_on'], funnel['stage_3_fixed'], funnel['stage_4_closed']]
retention = [100.0, counts[1]/counts[0]*100, counts[2]/counts[0]*100, counts[3]/counts[0]*100]

funnel_df = pd.DataFrame({'Stage': stages, 'Complaints': counts, 'Retention_%': [round(r, 2) for r in retention]})
print(funnel_df.to_string(index=False))
print(f"\\nOverall Lifecycle Completion Rate: {funnel['completion_rate_pct']:.2f}%")"""),
        md(
            "> **Finding:** 74.83% of complaints reach \"closed\". The biggest drop is the last step: waiting for the student to confirm, or for the 48-hour auto-close."
        ),
        md("### 8. Summary"),
        code("""ops_summary = pd.DataFrame([
    {"Operational Metric": "Total Campus Complaints", "Value": f"{total_records:,}"},
    {"Operational Metric": "Overall SLA Breach Rate", "Value": f"{overall_breach:.2f}%"},
    {"Operational Metric": "Slowest department", "Value": f"{dept_df.iloc[0]['Department']} ({dept_df.iloc[0]['Breach_Rate_%']}%)"},
    {"Operational Metric": "Median Turnaround Time", "Value": f"{res['median_hours']:.1f} hours"},
    {"Operational Metric": "Funnel Completion Rate", "Value": f"{funnel['completion_rate_pct']:.2f}%"}
])
print(ops_summary.to_string(index=False))
conn.close()"""),
        md(
            "> **Conclusion (synthetic data):** the slow spots I planted show up clearly: the civil department and critical priority. Coordinator workload does not explain late complaints here. These are made-up numbers, not a real campus."
        ),
    ]
    create_notebook(
        nb2_cells, nb_dir / "02_operational_kpis_and_workload_analytics.ipynb"
    )

    # NOTEBOOK 3: SLA Breach Prediction Model
    nb3_cells = [
        md(
            "# 03. Guessing which complaints will be late\n\n> **Synthetic data.** Made up on purpose to test the analysis.\n\nA model that guesses, when a complaint is created, whether it will miss its deadline. It trains on January to September and is tested on October to December, so it never sees the future. Logistic regression and random forest are compared.\n\nNote: this notebook rebuilds a smaller version of the model (no complaint category, and rows with no location are left out). So its scores differ a little from `reports/metrics.json`, which comes from `run_campuspulse_analytics.py`. Both are printed side by side."
        ),
        md(
            "### 1. How is the data split?"
        ),
        code("""import sqlite3
import pandas as pd
import numpy as np
import json
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, precision_recall_curve, auc, brier_score_loss, classification_report

conn = sqlite3.connect('../data/campus_pulse_warehouse.db')
with open('../reports/metrics.json') as f:
    metrics = json.load(f)

pred = metrics['predictive_model']
print(f"Split Strategy: {pred['split_type']}")
print(f"Training Samples (Jan-Sep): {pred['train_samples']:,} ({pred['train_samples']/50000*100:.1f}%)")
print(f"Test Samples (Oct-Dec):     {pred['test_samples']:,} ({pred['test_samples']/50000*100:.1f}%)")"""),
        md(
            "> **Finding:** Train on Jan 1 to Sep 30, test on Oct 1 to Dec 31. The model is never tested on months it trained on."
        ),
        md("### 2. Which inputs does the model use?"),
        code("""df_model = pd.read_sql_query(\"\"\"
    SELECT 
        c.created_at,
        c.is_breached,
        p.priority_name,
        d.department_name,
        l.location_type,
        strftime('%H', c.created_at) as hour_of_day,
        strftime('%w', c.created_at) as day_of_week
    FROM fact_complaints c
    JOIN dim_priority p ON c.priority_key = p.priority_key
    JOIN dim_department d ON c.department_key = d.department_key
    JOIN dim_location l ON c.location_key = l.location_key
\"\"\", conn)

print(f"Feature Matrix Shape: {df_model.shape}")
print(df_model.head(3))"""),
        md(
            "> **Finding:** Only what is known when the complaint is created: priority, department, type of place, hour and weekday. Nothing from after the repair."
        ),
        md(
            "### 3. Encode the inputs and split by date"
        ),
        code("""df_encoded = pd.get_dummies(df_model, columns=['priority_name', 'department_name', 'location_type', 'day_of_week'], drop_first=True)
df_encoded['created_at'] = pd.to_datetime(df_encoded['created_at'])

train_df = df_encoded[df_encoded['created_at'] < '2024-10-01'].drop(columns=['created_at'])
test_df = df_encoded[df_encoded['created_at'] >= '2024-10-01'].drop(columns=['created_at'])

X_train = train_df.drop(columns=['is_breached'])
y_train = train_df['is_breached']
X_test = test_df.drop(columns=['is_breached'])
y_test = test_df['is_breached']

print(f"X_train Shape: {X_train.shape} | X_test Shape: {X_test.shape}")
print(f"Train Breach Rate: {y_train.mean()*100:.2f}% | Test Breach Rate: {y_test.mean()*100:.2f}%")"""),
        md(
            "> **Finding:** The share of late complaints is about the same in train and test (27.75% vs 28.03%)."
        ),
        md(
            "### 4. Logistic regression"
        ),
        code("""lr = LogisticRegression(max_iter=500, random_state=42)
lr.fit(X_train, y_train)
lr_preds = lr.predict_proba(X_test)[:, 1]
lr_auc = roc_auc_score(y_test, lr_preds)
print(f"Logistic regression ROC-AUC: {lr_auc:.4f} (main run: {pred['logistic_regression']['roc_auc']:.4f})")"""),
        md(
            "> **Finding:** Logistic regression scores ROC-AUC 0.7974 here (0.7983 in the main run)."
        ),
        md(
            "### 5. Random forest"
        ),
        code("""rf = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
rf.fit(X_train, y_train)
rf_preds = rf.predict_proba(X_test)[:, 1]

rf_auc = roc_auc_score(y_test, rf_preds)
precision, recall, _ = precision_recall_curve(y_test, rf_preds)
pr_auc = auc(recall, precision)
brier = brier_score_loss(y_test, rf_preds)

print(f"Random forest ROC-AUC: {rf_auc:.4f} (main run: {pred['random_forest']['roc_auc']:.4f})")
print(f"Random forest PR-AUC:  {pr_auc:.4f} (main run: {pred['random_forest']['pr_auc']:.4f})")
print(f"Brier score:           {brier:.4f} (main run: {pred['random_forest']['brier_score']:.4f})")"""),
        md(
            "> **Finding:** Random forest scores ROC-AUC 0.7926 here (0.7987 in the main run). The two models are about equally good, so the simpler one is enough."
        ),
        md("### 6. What does the model rely on? (main run)"),
        code("""top_features = pred['top_features']
feat_df = pd.DataFrame(top_features)
print(feat_df.to_string(index=False))

fig, ax = plt.subplots(figsize=(8, 4))
ax.barh(feat_df['feature'][::-1], feat_df['importance_pct'][::-1], color='#3b82f6')
ax.set_title('Top Features Driving SLA Breach Predictions (%)')
ax.set_xlabel('Importance (%)')
plt.tight_layout()
plt.show()"""),
        md(
            "> **Finding:** Critical priority (50.89%) and the civil department (13.84%) make up almost two-thirds of the importance."
        ),
        md(
            "### 7. Precision and recall at a 0.5 cut-off"
        ),
        code("""rf_class_preds = (rf_preds >= 0.5).astype(int)
print(classification_report(y_test, rf_class_preds, target_names=['On time', 'Late']))"""),
        md(
            "> **Finding:** At a 0.5 cut-off, 82% of the complaints flagged as late really are late, but only about half of the late ones (52%) get flagged."
        ),
        md("### 8. Summary"),
        code("""lr_brier = brier_score_loss(y_test, lr_preds)
model_summary = pd.DataFrame([
    {"Model": "Logistic regression", "ROC_AUC": f"{lr_auc:.4f}", "Brier": f"{lr_brier:.4f}"},
    {"Model": "Random forest", "ROC_AUC": f"{rf_auc:.4f}", "Brier": f"{brier:.4f}"}
])
print(model_summary.to_string(index=False))
conn.close()"""),
        md(
            "> **Conclusion (synthetic data):** both models find the planted pattern (critical priority, civil department) about equally well. Logistic regression is simpler and just as good. This tests the method; it says nothing about a real campus."
        ),
    ]
    create_notebook(nb3_cells, nb_dir / "03_sla_breach_prediction_model.ipynb")


def create_notebook(cells, output_path: Path):
    if output_path.exists():
        try:
            with open(output_path, "r", encoding="utf-8") as f:
                existing = json.load(f)
            code_cells = [
                c for c in existing.get("cells", []) if c.get("cell_type") == "code"
            ]
            if len(code_cells) >= 8 and all(
                len(c.get("outputs", [])) > 0 for c in code_cells
            ):
                print(f"[=] Preserving fully-executed notebook: {output_path.name}")
                return
        except Exception:
            pass
    nb = make_notebook(cells)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(nb, f, indent=2)
    print(f"[+] Written notebook: {output_path.name} ({len(cells)} cells)")


if __name__ == "__main__":
    build_all()
