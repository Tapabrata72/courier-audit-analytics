"""
BI Exporter
Creates clean analytics tables for Power BI and Tableau.
"""
import os
import pandas as pd


def _safe_rate(numerator, denominator):
    return round((numerator / denominator * 100), 2) if denominator else 0


def export_bi_marts(audit_df, scorecard_df, out_dir="data/bi"):
    """Export star-schema friendly CSV files for BI tools."""
    os.makedirs(out_dir, exist_ok=True)

    fact = audit_df.copy()
    fact["date"] = pd.to_datetime(fact["date"])
    fact["month"] = fact["date"].dt.strftime("%Y-%m")
    fact["quarter"] = "Q" + fact["date"].dt.quarter.astype(str)
    fact["year"] = fact["date"].dt.year
    fact["dispute_status"] = fact["charge_overcharged"].map(
        {True: "Ready for dispute", False: "No dispute"}
    )
    fact["fraud_type"] = "Clean"
    fact.loc[fact["weight_overcharged"], "fraud_type"] = "Weight inflation"
    fact.loc[fact["zone_upgraded"], "fraud_type"] = "Zone upgrade"
    fact.loc[fact["weight_overcharged"] & fact["zone_upgraded"], "fraud_type"] = "Weight + zone"
    fact["recovery_priority"] = pd.cut(
        fact["anomaly_score"],
        bins=[-1, 25, 60, 85, 100],
        labels=["Low", "Medium", "High", "Critical"],
    )

    fact_cols = [
        "order_id", "date", "month", "quarter", "year", "courier", "customer_city",
        "customer_pincode", "sku", "qty", "distance_km", "correct_zone",
        "invoiced_zone", "zone_upgraded", "weight_basis", "dead_weight_kg",
        "vol_weight_kg", "chargeable_weight_kg", "invoiced_weight_kg",
        "weight_diff_kg", "weight_overcharged", "expected_charge_inr",
        "invoiced_charge_inr", "charge_diff_inr", "charge_overcharged",
        "fraud_type", "dispute_status", "recovery_priority", "anomaly_score",
        "z_score", "iqr_outlier", "z_outlier", "anomaly_flag",
    ]
    fact[fact_cols].to_csv(os.path.join(out_dir, "fact_courier_audit.csv"), index=False)

    dim_courier = scorecard_df.copy()
    dim_courier["share_of_recovery_pct"] = (
        dim_courier["total_overcharge_inr"]
        / dim_courier["total_overcharge_inr"].sum()
        * 100
    ).round(2)
    dim_courier.to_csv(os.path.join(out_dir, "dim_courier.csv"), index=False)

    dim_city = (
        fact.groupby(["customer_city", "customer_pincode"], as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            overcharged_orders=("charge_overcharged", "sum"),
            total_recoverable_inr=("charge_diff_inr", lambda s: s[s > 0].sum()),
            avg_distance_km=("distance_km", "mean"),
            avg_anomaly_score=("anomaly_score", "mean"),
        )
    )
    dim_city["overcharge_rate_pct"] = dim_city.apply(
        lambda r: _safe_rate(r["overcharged_orders"], r["total_orders"]), axis=1
    )
    dim_city = dim_city.sort_values("total_recoverable_inr", ascending=False)
    dim_city.to_csv(os.path.join(out_dir, "dim_city.csv"), index=False)

    dim_date = (
        fact.groupby(["date", "month", "quarter", "year"], as_index=False)
        .agg(
            orders=("order_id", "count"),
            overcharged_orders=("charge_overcharged", "sum"),
            recoverable_inr=("charge_diff_inr", lambda s: s[s > 0].sum()),
            avg_anomaly_score=("anomaly_score", "mean"),
        )
    )
    dim_date["overcharge_rate_pct"] = dim_date.apply(
        lambda r: _safe_rate(r["overcharged_orders"], r["orders"]), axis=1
    )
    dim_date.to_csv(os.path.join(out_dir, "dim_date.csv"), index=False)

    dispute_queue = (
        fact[fact["charge_diff_inr"] > 0]
        .sort_values(["charge_diff_inr", "anomaly_score"], ascending=False)
        .head(50)
    )
    dispute_queue[
        [
            "order_id", "courier", "customer_city", "date", "correct_zone",
            "invoiced_zone", "expected_charge_inr", "invoiced_charge_inr",
            "charge_diff_inr", "fraud_type", "recovery_priority", "anomaly_score",
        ]
    ].to_csv(os.path.join(out_dir, "dispute_queue.csv"), index=False)

    summary = pd.DataFrame(
        [
            {
                "metric": "total_orders",
                "value": int(len(fact)),
                "description": "Orders audited through the reconciliation pipeline",
            },
            {
                "metric": "overcharged_orders",
                "value": int(fact["charge_overcharged"].sum()),
                "description": "Orders with billable charge difference above tolerance",
            },
            {
                "metric": "overcharge_rate_pct",
                "value": _safe_rate(fact["charge_overcharged"].sum(), len(fact)),
                "description": "Share of audited orders that should be disputed",
            },
            {
                "metric": "total_recoverable_inr",
                "value": round(fact.loc[fact["charge_diff_inr"] > 0, "charge_diff_inr"].sum(), 2),
                "description": "Total amount recoverable from courier invoices",
            },
            {
                "metric": "annualized_recovery_at_10k_orders_month",
                "value": round(
                    fact.loc[fact["charge_diff_inr"] > 0, "charge_diff_inr"].sum()
                    / len(fact)
                    * 10000
                    * 12,
                    2,
                ),
                "description": "Projected annual recovery if the same leakage rate scales",
            },
        ]
    )
    summary.to_csv(os.path.join(out_dir, "kpi_summary.csv"), index=False)

    dictionary = pd.DataFrame(
        [
            ["fact_courier_audit", "charge_diff_inr", "Invoiced charge minus expected charge"],
            ["fact_courier_audit", "fraud_type", "Clean, weight inflation, zone upgrade, or both"],
            ["fact_courier_audit", "recovery_priority", "Priority band derived from anomaly score"],
            ["dim_courier", "risk_grade", "Courier-level grade based on overcharge rate"],
            ["dim_city", "total_recoverable_inr", "City-level recoverable leakage"],
            ["dispute_queue", "anomaly_score", "0-100 statistical anomaly score for prioritization"],
        ],
        columns=["table_name", "column_name", "business_definition"],
    )
    dictionary.to_csv(os.path.join(out_dir, "data_dictionary.csv"), index=False)

    return out_dir
