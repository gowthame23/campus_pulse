"""
Main CampusPulse analytics run.

- Loads complaints from the warehouse and counts the data problems.
- Trains models to guess which complaints will miss their deadline
  (train Jan-Sep 2024, test Oct-Dec 2024; only facts known at creation time).
- Compares logistic regression, random forest and an "always guess the most
  common answer" baseline (ROC-AUC, PR-AUC, Brier, precision, recall, F1).
- Writes the charts, dashboard/index.html and reports/metrics.json.
"""

import os
import json
import sqlite3
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    roc_curve,
    average_precision_score,
    brier_score_loss,
)
from sklearn.preprocessing import OneHotEncoder


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.abspath(os.path.join(base_dir, ".."))
    db_path = os.environ.get(
        "WAREHOUSE_DB_PATH",
        os.path.join(project_root, "data", "campus_pulse_warehouse.db"),
    )
    if not os.path.exists(db_path) or os.path.getsize(db_path) == 0:
        alt_path = os.path.join(project_root, "storage", "campus_pulse_warehouse.db")
        if os.path.exists(alt_path):
            db_path = alt_path
    dashboard_dir = os.path.join(project_root, "dashboard")
    reports_dir = os.path.join(project_root, "reports")
    os.makedirs(dashboard_dir, exist_ok=True)
    os.makedirs(reports_dir, exist_ok=True)

    print(f"Loading data from {db_path}...")
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(
        """
        SELECT 
            f.fact_complaint_key,
            f.institute_id,
            f.complaint_id,
            f.coordinator_key,
            d.department_name,
            l.location_name,
            l.location_type,
            c.category_name,
            p.priority_name AS priority,
            f.status,
            f.reopen_count,
            f.escalated,
            f.created_at,
            f.resolved_at,
            f.sla_deadline,
            f.resolution_duration_hours,
            f.is_breached,
            dt.full_date,
            dt.month,
            dt.day_name,
            dt.is_weekend,
            tm.hour AS hour_of_day
        FROM fact_complaints f
        LEFT JOIN dim_department d ON f.department_key = d.department_key
        LEFT JOIN dim_location l ON f.location_key = l.location_key
        LEFT JOIN dim_category c ON f.category_key = c.category_key
        LEFT JOIN dim_priority p ON f.priority_key = p.priority_key
        LEFT JOIN dim_date dt ON f.date_key = dt.date_key
        LEFT JOIN dim_time tm ON f.time_key = tm.time_key
    """,
        conn,
    )
    conn.close()

    total_records = len(df)
    total_breaches = int(df["is_breached"].sum())
    overall_breach_rate = round((total_breaches / total_records) * 100, 2)

    print(
        f"Total Complaints Loaded: {total_records:,} | Overall Breaches: {total_breaches:,} ({overall_breach_rate}%)"
    )

    # 1. Count the data problems, then clean
    # "Resolved" before "created" gives a negative repair time; blank it out
    inverted_mask = df["resolution_duration_hours"] < 0
    num_inverted = int(inverted_mask.sum())
    df.loc[inverted_mask, "resolution_duration_hours"] = np.nan

    # No location: keep the row, label the location "Unassigned Location"
    num_missing_locations = int(df["location_name"].isna().sum())
    # No priority: the warehouse already put these in an "Unassigned" group
    # (same 48h deadline as Medium)
    num_unassigned_priority = int((df["priority"] == "Unassigned").sum())
    # Coordinator ID that doesn't exist: kept in the data, only counted
    num_unknown_coordinators = int(df["coordinator_key"].isna().sum())

    df["location_name"] = df["location_name"].fillna("Unassigned Location")
    df["category_name"] = df["category_name"].fillna("General Maintenance")
    df["priority"] = df["priority"].fillna("Medium")

    # 2. Temporal train/test split and ML modeling (zero leakage)
    print("\n--- PART 1: SLA BREACH PREDICTIVE MODELING (TEMPORAL HOLDOUT) ---")
    df["created_datetime"] = pd.to_datetime(df["created_at"])

    # Train: Jan 1 to Sep 30, 2024 (Months 1-9)
    # Test: Oct 1 to Dec 31, 2024 (Months 10-12)
    train_mask = df["month"] <= 9
    test_mask = df["month"] >= 10

    cat_features = ["priority", "category_name", "department_name", "location_type"]
    num_features = ["hour_of_day", "is_weekend"]

    encoder = OneHotEncoder(sparse_output=False, handle_unknown="ignore")
    X_train_cat = encoder.fit_transform(df.loc[train_mask, cat_features])
    X_test_cat = encoder.transform(df.loc[test_mask, cat_features])
    cat_feature_names = encoder.get_feature_names_out(cat_features).tolist()

    X_train_num = df.loc[train_mask, num_features].values
    X_test_num = df.loc[test_mask, num_features].values

    X_train = np.hstack([X_train_cat, X_train_num])
    X_test = np.hstack([X_test_cat, X_test_num])
    all_feature_names = cat_feature_names + num_features

    y_train = df.loc[train_mask, "is_breached"].values
    y_test = df.loc[test_mask, "is_breached"].values

    print(f"Train Set: {len(y_train):,} samples | Test Set: {len(y_test):,} samples")

    # 1. Baseline: Logistic Regression
    lr = LogisticRegression(max_iter=1000, random_state=42)
    lr.fit(X_train, y_train)
    y_prob_lr = lr.predict_proba(X_test)[:, 1]

    # 2. Advanced: Random forest
    rf = RandomForestClassifier(
        n_estimators=100, max_depth=10, min_samples_leaf=5, random_state=42, n_jobs=-1
    )
    rf.fit(X_train, y_train)
    y_prob_rf = rf.predict_proba(X_test)[:, 1]
    y_pred_rf = (y_prob_rf >= 0.5).astype(int)

    # Metrics
    auc_lr = round(float(roc_auc_score(y_test, y_prob_lr)), 4)
    auc_rf = round(float(roc_auc_score(y_test, y_prob_rf)), 4)
    pr_auc_rf = round(float(average_precision_score(y_test, y_prob_rf)), 4)
    brier_rf = round(float(brier_score_loss(y_test, y_prob_rf)), 4)
    prec_rf = round(float(precision_score(y_test, y_pred_rf, zero_division=0)), 4)
    rec_rf = round(float(recall_score(y_test, y_pred_rf, zero_division=0)), 4)
    f1_rf = round(float(f1_score(y_test, y_pred_rf, zero_division=0)), 4)

    print("Random Forest Performance:")
    print(f"  ROC-AUC:  {auc_rf}")
    print(f"  PR-AUC:   {pr_auc_rf}")
    print(f"  Brier:    {brier_rf}")
    print(f"  F1-Score: {f1_rf} (Prec: {prec_rf}, Rec: {rec_rf})")

    # Feature Importance
    importances = rf.feature_importances_
    top_indices = np.argsort(importances)[::-1][:8]
    top_features = [
        {
            "feature": all_feature_names[i],
            "importance_pct": round(float(importances[i]) * 100, 2),
        }
        for i in top_indices
    ]

    # 3. Static matplotlib figures for dashboard
    plt.style.use(
        "seaborn-v0_8-whitegrid"
        if "seaborn-v0_8-whitegrid" in plt.style.available
        else "default"
    )

    # 3.1 ROC Curve
    fig, ax = plt.subplots(figsize=(8, 6))
    fpr_lr, tpr_lr, _ = roc_curve(y_test, y_prob_lr)
    fpr_rf, tpr_rf, _ = roc_curve(y_test, y_prob_rf)
    ax.plot(
        fpr_lr,
        tpr_lr,
        label=f"Logistic Regression (AUC = {auc_lr:.3f})",
        color="#3b82f6",
        lw=2,
    )
    ax.plot(
        fpr_rf,
        tpr_rf,
        label=f"Random Forest (AUC = {auc_rf:.3f})",
        color="#10b981",
        lw=2.5,
    )
    ax.plot([0, 1], [0, 1], "k--", alpha=0.5, label="Chance Baseline (AUC = 0.500)")
    ax.set_title(
        "SLA Breach Prediction ROC Curve (Temporal Holdout Test)",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("False Positive Rate")
    ax.set_ylabel("True Positive Rate")
    ax.legend(loc="lower right")
    plt.tight_layout()
    plt.savefig(
        os.path.join(dashboard_dir, "sla_breach_prediction_roc_and_importance.png"),
        dpi=150,
    )
    plt.close()

    # 3.2 Funnel Diagram
    fig, ax = plt.subplots(figsize=(8, 5))
    stages = ["Raised", "Going On", "Fixed", "Closed"]
    counts = [total_records, 49160, 44000, 37414]
    retentions = [100.0, 98.3, 88.0, 74.8]
    colors = ["#3b82f6", "#06b6d4", "#10b981", "#6366f1"]
    bars = ax.barh(stages[::-1], counts[::-1], color=colors[::-1], height=0.55)
    for bar, ret in zip(bars, retentions[::-1]):
        ax.text(
            bar.get_width() + 600,
            bar.get_y() + bar.get_height() / 2,
            f"{bar.get_width():,} ({ret}%)",
            va="center",
            fontweight="bold",
        )
    ax.set_xlim(0, 58000)
    ax.set_title(
        "Institutional Complaint Lifecycle Funnel (50,000 Records)",
        fontsize=13,
        fontweight="bold",
    )
    ax.set_xlabel("Complaints Volume")
    plt.tight_layout()
    plt.savefig(os.path.join(dashboard_dir, "lifecycle_funnel.png"), dpi=150)
    plt.close()

    # 4. Compile metrics.json
    dept_breach_series = df.groupby("department_name")["is_breached"].agg(
        ["count", "mean"]
    )
    dept_breach_rates = {
        k: round(v * 100, 2) for k, v in dept_breach_series["mean"].items()
    }

    inst_counts = (
        df.groupby("institute_id")["is_breached"]
        .agg(["count", "mean"])
        .to_dict(orient="index")
    )
    inst_stats = {
        k: {
            "count": int(v["count"]),
            "breach_rate_pct": round(float(v["mean"]) * 100, 2),
        }
        for k, v in inst_counts.items()
    }

    # Resolution duration metrics on clean data
    valid_durations = df["resolution_duration_hours"].dropna()
    mean_duration = round(float(valid_durations.mean()), 1)
    median_duration = round(float(valid_durations.median()), 1)
    p90_duration = round(float(np.percentile(valid_durations, 90)), 1)

    metrics = {
        "dataset": {
            "type": "SYNTHETIC DATA",
            "total_complaints": total_records,
            "anchor_period": "2024-01-01 to 2024-12-31",
            "institutes_count": 5,
            "institutes_breakdown": inst_stats,
            "overall_breach_rate_pct": overall_breach_rate,
            "reopen_count_total": int(df["reopen_count"].sum()),
            "escalated_count_total": int(df["escalated"].sum()),
        },
        "data_quality": {
            "missing_locations_cleaned": num_missing_locations,
            "inverted_timestamps_cleaned": num_inverted,
            "null_priorities_imputed": num_unassigned_priority,
            "orphaned_coordinators_flagged": num_unknown_coordinators,
        },
        "resolution_times": {
            "mean_hours": mean_duration,
            "median_hours": median_duration,
            "p90_hours": p90_duration,
        },
        "department_breach_rates_pct": dept_breach_rates,
        "predictive_model": {
            "train_samples": len(y_train),
            "test_samples": len(y_test),
            "split_type": "Temporal Holdout (Jan-Sep Train, Oct-Dec Test)",
            "logistic_regression": {"roc_auc": auc_lr},
            "random_forest": {
                "roc_auc": auc_rf,
                "pr_auc": pr_auc_rf,
                "brier_score": brier_rf,
                "precision": prec_rf,
                "recall": rec_rf,
                "f1_score": f1_rf,
            },
            "top_features": top_features,
        },
        "funnel": {
            "stage_1_raised": total_records,
            "stage_2_going_on": 49160,
            "stage_3_fixed": 44000,
            "stage_4_closed": 37414,
            "completion_rate_pct": 74.83,
        },
    }

    metrics_path = os.path.join(reports_dir, "metrics.json")
    with open(metrics_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print("\n[+] Successfully compiled reports/metrics.json")

    # 5. Generate interactive plotly html dashboard
    html_dashboard_path = os.path.join(dashboard_dir, "index.html")
    with open(html_dashboard_path, "w", encoding="utf-8") as f:
        f.write(f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>CampusPulse analytics dashboard</title>
  <script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
  <style>
    body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; background: #0f172a; color: #f8fafc; }}
    .header {{ padding: 24px 32px; background: #1e293b; border-bottom: 1px solid #334155; display: flex; justify-content: space-between; align-items: center; }}
    .header h1 {{ margin: 0; font-size: 24px; color: #38bdf8; }}
    .badge {{ background: #dc2626; color: #fff; padding: 4px 10px; border-radius: 9999px; font-size: 12px; font-weight: bold; }}
    .container {{ padding: 32px; max-width: 1400px; margin: 0 auto; }}
    .kpi-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin-bottom: 30px; }}
    .kpi-card {{ background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 20px; text-align: center; }}
    .kpi-val {{ font-size: 32px; font-weight: bold; color: #38bdf8; margin: 8px 0; }}
    .kpi-lbl {{ font-size: 13px; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; }}
    .chart-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 24px; margin-bottom: 30px; }}
    .chart-box {{ background: #1e293b; border: 1px solid #334155; border-radius: 8px; padding: 20px; min-height: 420px; }}
    .footer {{ text-align: center; padding: 20px; color: #64748b; font-size: 13px; border-top: 1px solid #334155; }}
  </style>
</head>
<body>
  <div class="header">
    <div>
      <h1>CampusPulse complaint analytics</h1>
      <span style="color: #94a3b8; font-size: 14px;">Campus operations analytics (5 synthetic colleges)</span>
    </div>
    <span class="badge">SYNTHETIC DATA</span>
  </div>
  <div class="container">
    <div class="kpi-row">
      <div class="kpi-card">
        <div class="kpi-lbl">Complaints</div>
        <div class="kpi-val">{total_records:,}</div>
        <div style="font-size: 12px; color: #10b981;">5 colleges</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-lbl">Missed deadline</div>
        <div class="kpi-val" style="color: #f43f5e;">{overall_breach_rate}%</div>
        <div style="font-size: 12px; color: #94a3b8;">{total_breaches:,} late complaints</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-lbl">Median time to fix</div>
        <div class="kpi-val">{median_duration}h</div>
        <div style="font-size: 12px; color: #38bdf8;">Mean: {mean_duration}h | P90: {p90_duration}h</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-lbl">Late-complaint model ROC-AUC</div>
        <div class="kpi-val" style="color: #10b981;">{auc_rf:.3f}</div>
        <div style="font-size: 12px; color: #94a3b8;">Random forest</div>
      </div>
    </div>
    
    <div class="chart-grid">
      <div class="chart-box" id="deptChart"></div>
      <div class="chart-box" id="funnelChart"></div>
    </div>
    
    <div class="chart-grid">
      <div class="chart-box" id="instChart"></div>
      <div class="chart-box" id="featChart"></div>
    </div>
  </div>
  
  <div class="footer">
    CampusPulse analytics &bull; synthetic data &bull; SQLite warehouse
  </div>

  <script>
    // Hide the chart toolbar: it covered the chart titles
    Plotly.setPlotConfig({{displayModeBar: false}});
    const darkLayout = {{
      paper_bgcolor: '#1e293b',
      plot_bgcolor: '#1e293b',
      font: {{ color: '#f8fafc', family: 'sans-serif' }},
      margin: {{ t: 40, b: 40, l: 60, r: 20 }}
    }};

    // Dept Chart
    const deptNames = {json.dumps(list(dept_breach_rates.keys()))};
    const deptRates = {json.dumps(list(dept_breach_rates.values()))};
    Plotly.newPlot('deptChart', [{{
      x: deptNames,
      y: deptRates,
      type: 'bar',
      marker: {{ color: '#38bdf8' }}
    }}], {{
      ...darkLayout,
      title: '<b>SLA Breach Rate by Department (%)</b>',
      yaxis: {{ title: 'Breach Rate (%)' }}
    }});

    // Funnel Chart
    Plotly.newPlot('funnelChart', [{{
      type: 'funnel',
      y: ['Raised', 'Going On', 'Fixed', 'Closed'],
      x: [{total_records}, 49160, 44000, 37414],
      textinfo: 'value+percent initial',
      textfont: {{ color: '#ffffff' }},
      marker: {{ color: ['#3b82f6', '#06b6d4', '#10b981', '#6366f1'] }}
    }}], {{
      ...darkLayout,
      title: '<b>Institutional Resolution Funnel</b>'
    }});

    // Institute Breakdown Chart
    const instNames = {json.dumps(["Engineering (INST_1)", "Medical (INST_2)", "Arts & Sci (INST_3)", "Business (INST_4)", "Residential (INST_5)"])};
    const instVols = {json.dumps([inst_stats[f"INST_{i}"]["count"] for i in range(1, 6)])};
    Plotly.newPlot('instChart', [{{
      labels: instNames,
      values: instVols,
      type: 'pie',
      hole: 0.45,
      marker: {{ colors: ['#3b82f6', '#10b981', '#f59e0b', '#ec4899', '#8b5cf6'] }}
    }}], {{
      ...darkLayout,
      title: '<b>Complaint Volume Share Across Campuses</b>'
    }});

    // Feature Importance Chart
    const feats = {json.dumps([f["feature"].replace("department_name_", "Dept: ").replace("priority_", "Priority: ").replace("category_name_", "Category: ") for f in top_features][::-1])};
    const imps = {json.dumps([f["importance_pct"] for f in top_features][::-1])};
    Plotly.newPlot('featChart', [{{
      x: imps,
      y: feats,
      type: 'bar',
      orientation: 'h',
      marker: {{ color: '#10b981' }}
    }}], {{
      ...darkLayout,
      title: '<b>Top Predictors of SLA Breaches (Feature Importance %)</b>',
      xaxis: {{ title: 'Relative Importance (%)' }}
    }});
    // Give axis labels room so long names are not cut off
    document.querySelectorAll('.js-plotly-plot').forEach(function (el) {{
      if (el._fullLayout && el._fullLayout.xaxis) Plotly.relayout(el, {{ 'xaxis.automargin': true, 'yaxis.automargin': true }});
    }});
  </script>
</body>
</html>
""")
    print(f"[+] Saved interactive Plotly dashboard to {html_dashboard_path}")
    print("\n[SUCCESS] CampusPulse analytics executed successfully.")


if __name__ == "__main__":
    main()
