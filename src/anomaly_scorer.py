"""
Anomaly Scorer
Flags orders with statistically unusual overcharges using IQR and Z-score.
Produces a courier risk scorecard.
"""
import pandas as pd
import numpy as np
from scipy import stats
import yaml

def load_config(path="config.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)

def flag_anomalies(audit_df, config=None):
    """
    Apply IQR + Z-score dual flagging on charge differences.
    Returns df with anomaly_flag and anomaly_score columns.
    """
    if config is None:
        config = load_config()

    z_thresh = config["discrepancy_thresholds"]["anomaly_z_score"]
    df = audit_df.copy()

    charge_col = "charge_diff_inr"
    if charge_col not in df.columns:
        return df

    vals = df[charge_col].fillna(0)

    # Z-score method
    z_scores = np.abs(stats.zscore(vals))
    df["z_score"] = z_scores.round(3)

    # IQR method
    Q1, Q3 = vals.quantile(0.25), vals.quantile(0.75)
    IQR = Q3 - Q1
    upper_fence = Q3 + 1.5 * IQR

    df["iqr_outlier"] = vals > upper_fence
    df["z_outlier"] = z_scores > z_thresh
    df["anomaly_flag"] = df["iqr_outlier"] | df["z_outlier"]

    # Composite score (0-100)
    z_norm = np.clip(z_scores / z_thresh, 0, 1)
    iqr_norm = np.clip((vals - upper_fence) / (upper_fence + 1), 0, 1)
    df["anomaly_score"] = (z_norm * 50 + iqr_norm * 50).round(1)

    return df


def courier_scorecard(audit_df):
    """
    Per-courier risk scorecard with letter grade.
    """
    grp = audit_df.groupby("courier")

    total_orders = grp.size()
    overcharged = grp["charge_overcharged"].sum() if "charge_overcharged" in audit_df.columns else grp.size() * 0
    overcharge_rate = overcharged / total_orders
    total_overcharge_inr = grp["charge_diff_inr"].apply(lambda x: x[x > 0].sum())
    avg_anomaly_score = grp["anomaly_score"].mean() if "anomaly_score" in audit_df.columns else grp.size() * 0
    zone_fraud = grp["zone_upgraded"].sum() if "zone_upgraded" in audit_df.columns else grp.size() * 0
    weight_fraud = grp["weight_overcharged"].sum() if "weight_overcharged" in audit_df.columns else grp.size() * 0

    scorecard = pd.DataFrame({
        "total_orders": total_orders,
        "overcharged_orders": overcharged.astype(int),
        "overcharge_rate_pct": (overcharge_rate * 100).round(1),
        "zone_misclassifications": zone_fraud.astype(int),
        "weight_inflations": weight_fraud.astype(int),
        "total_overcharge_inr": total_overcharge_inr.round(2),
        "avg_anomaly_score": avg_anomaly_score.round(1),
    }).reset_index()

    # Risk grade
    def grade(row):
        score = row["overcharge_rate_pct"]
        if score < 5: return "A - Low Risk"
        elif score < 15: return "B - Medium Risk"
        elif score < 25: return "C - High Risk"
        else: return "D - Critical"

    scorecard["risk_grade"] = scorecard.apply(grade, axis=1)
    scorecard = scorecard.sort_values("total_overcharge_inr", ascending=False)
    return scorecard


def top_fraudulent_orders(audit_df, n=20):
    """Return top N orders by overcharge amount"""
    df = audit_df[audit_df["charge_diff_inr"] > 0].copy()
    return df.nlargest(n, "charge_diff_inr")[
        ["order_id", "courier", "customer_city", "distance_km",
         "correct_zone", "invoiced_zone", "expected_charge_inr",
         "invoiced_charge_inr", "charge_diff_inr", "anomaly_score"]
    ]
