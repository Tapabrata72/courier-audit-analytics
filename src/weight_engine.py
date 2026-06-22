"""
Weight Reconciliation Engine
Computes dead weight, volumetric weight, chargeable weight,
and flags discrepancies against courier invoiced weight.
"""
import pandas as pd
import numpy as np
import yaml

def load_config(path="config.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)

def compute_volumetric_weight(length_cm, breadth_cm, height_cm, qty=1, divisor=5000):
    """Volumetric weight = (L x B x H x qty) / divisor"""
    return round((length_cm * breadth_cm * height_cm * qty) / divisor, 3)

def compute_dead_weight(unit_weight_kg, qty=1):
    return round(unit_weight_kg * qty, 3)

def compute_chargeable_weight(dead_weight, vol_weight):
    """Chargeable = max(dead, volumetric) — industry standard"""
    return round(max(dead_weight, vol_weight), 3)

def reconcile_weights(orders_df, sku_df, invoice_df, config=None):
    """
    Full weight reconciliation pipeline.
    Returns order-level audit DataFrame with weight flags.
    """
    if config is None:
        config = load_config()

    div = config.get("volumetric_divisor", 5000)
    tol = config.get("discrepancy_thresholds", {}).get("weight_tolerance_kg", 0.05)

    # Build SKU lookup
    sku = sku_df.set_index("sku")

    records = []
    for _, order in orders_df.iterrows():
        if order["sku"] not in sku.index:
            continue
        prod = sku.loc[order["sku"]]
        qty = order["qty"]

        dead_wt = compute_dead_weight(prod["weight_kg"], qty)
        vol_wt  = compute_volumetric_weight(
            prod["length_cm"], prod["breadth_cm"], prod["height_cm"], qty, div
        )
        chargeable = compute_chargeable_weight(dead_wt, vol_wt)
        weight_basis = "volumetric" if vol_wt > dead_wt else "dead"

        # Match invoice
        inv_rows = invoice_df[invoice_df["order_id"] == order["order_id"]]
        if inv_rows.empty:
            continue
        inv = inv_rows.iloc[0]

        invoiced_wt = inv["invoiced_weight_kg"]
        weight_diff = round(invoiced_wt - chargeable, 3)
        weight_overcharged = weight_diff > tol

        records.append({
            "order_id": order["order_id"],
            "sku": order["sku"],
            "qty": qty,
            "courier": order["courier"],
            "date": order["date"],
            "dead_weight_kg": dead_wt,
            "vol_weight_kg": vol_wt,
            "chargeable_weight_kg": chargeable,
            "weight_basis": weight_basis,
            "invoiced_weight_kg": invoiced_wt,
            "weight_diff_kg": weight_diff,
            "weight_overcharged": weight_overcharged,
        })

    return pd.DataFrame(records)


def weight_summary(reconciled_df):
    """Aggregate weight discrepancy stats by courier"""
    grp = reconciled_df.groupby("courier")
    summary = pd.DataFrame({
        "total_orders": grp.size(),
        "overcharged_orders": grp["weight_overcharged"].sum(),
        "overcharge_rate_pct": (grp["weight_overcharged"].mean() * 100).round(1),
        "avg_excess_kg": grp["weight_diff_kg"].apply(lambda x: x[x > 0].mean()).round(3),
        "total_excess_kg": grp["weight_diff_kg"].apply(lambda x: x[x > 0].sum()).round(3),
    }).reset_index()
    return summary
