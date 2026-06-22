"""
Report Generator
Produces Excel audit workbook and matplotlib charts for the dashboard.
"""
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import seaborn as sns
from openpyxl import Workbook
from openpyxl.styles import (PatternFill, Font, Alignment, Border, Side,
                              numbers)
from openpyxl.utils.dataframe import dataframe_to_rows
from openpyxl.chart import BarChart, Reference
import os

# ── Colour palette ────────────────────────────────────────────────────────────
DARK = "#0D1117"
CARD = "#161B22"
BORDER_C = "#30363D"
ACCENT = "#00E5A0"
ACCENT2 = "#FF6B6B"
ACCENT3 = "#FFA94D"
TEXT = "#E6EDF3"
TEXT2 = "#8B949E"

def set_chart_style():
    plt.rcParams.update({
        "figure.facecolor": DARK,
        "axes.facecolor": CARD,
        "axes.edgecolor": BORDER_C,
        "axes.labelcolor": TEXT,
        "xtick.color": TEXT2,
        "ytick.color": TEXT2,
        "text.color": TEXT,
        "grid.color": BORDER_C,
        "grid.linewidth": 0.5,
        "font.family": "DejaVu Sans",
        "font.size": 10,
    })

def plot_overcharge_by_courier(scorecard_df, out_dir):
    set_chart_style()
    fig, axes = plt.subplots(1, 2, figsize=(14, 5), facecolor=DARK)
    fig.suptitle("Courier Billing Audit — Overcharge Analysis", color=TEXT,
                 fontsize=14, fontweight="bold", y=1.02)

    couriers = scorecard_df["courier"].tolist()
    x = np.arange(len(couriers))
    colors = [ACCENT2, ACCENT3, ACCENT][:len(couriers)]

    # Chart 1: Total overcharge INR
    ax1 = axes[0]
    bars = ax1.bar(x, scorecard_df["total_overcharge_inr"], color=colors, width=0.5,
                   edgecolor=BORDER_C, linewidth=0.5)
    ax1.set_xticks(x)
    ax1.set_xticklabels(couriers, fontsize=11)
    ax1.set_ylabel("Total Overcharge (₹)", color=TEXT)
    ax1.set_title("Total Overcharged Amount by Courier", color=TEXT, fontsize=11, pad=12)
    ax1.yaxis.grid(True, alpha=0.3)
    ax1.set_axisbelow(True)
    for bar in bars:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2, h + 50,
                 f"₹{h:,.0f}", ha="center", va="bottom", color=TEXT, fontsize=9)

    # Chart 2: Overcharge rate %
    ax2 = axes[1]
    bars2 = ax2.bar(x, scorecard_df["overcharge_rate_pct"], color=colors, width=0.5,
                    edgecolor=BORDER_C, linewidth=0.5)
    ax2.set_xticks(x)
    ax2.set_xticklabels(couriers, fontsize=11)
    ax2.set_ylabel("Overcharge Rate (%)", color=TEXT)
    ax2.set_title("% Orders Overcharged by Courier", color=TEXT, fontsize=11, pad=12)
    ax2.yaxis.grid(True, alpha=0.3)
    ax2.set_axisbelow(True)
    ax2.axhline(y=10, color=ACCENT, linestyle="--", linewidth=1, alpha=0.7, label="10% threshold")
    ax2.legend(facecolor=CARD, edgecolor=BORDER_C, labelcolor=TEXT, fontsize=9)
    for bar in bars2:
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2, h + 0.3,
                 f"{h:.1f}%", ha="center", va="bottom", color=TEXT, fontsize=9)

    plt.tight_layout()
    path = os.path.join(out_dir, "overcharge_by_courier.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=DARK)
    plt.close()
    return path


def plot_fraud_breakdown(audit_df, out_dir):
    set_chart_style()
    fraud_types = {
        "Weight Inflation": int(audit_df.get("weight_overcharged", pd.Series([False]*len(audit_df))).sum()),
        "Zone Upgrade": int(audit_df.get("zone_upgraded", pd.Series([False]*len(audit_df))).sum()),
        "Both / Other": int((audit_df.get("charge_overcharged", pd.Series([False]*len(audit_df))) &
                            ~audit_df.get("weight_overcharged", pd.Series([False]*len(audit_df))) &
                            ~audit_df.get("zone_upgraded", pd.Series([False]*len(audit_df)))).sum()),
    }
    labels = list(fraud_types.keys())
    sizes = list(fraud_types.values())
    colors_pie = [ACCENT2, ACCENT3, ACCENT]

    fig, ax = plt.subplots(figsize=(7, 5), facecolor=DARK)
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, colors=colors_pie, autopct="%1.1f%%",
        startangle=140, pctdistance=0.75,
        wedgeprops=dict(edgecolor=DARK, linewidth=2)
    )
    for t in texts: t.set_color(TEXT)
    for at in autotexts: at.set_color(DARK); at.set_fontweight("bold")
    ax.set_title("Fraud Type Breakdown", color=TEXT, fontsize=12, fontweight="bold")
    plt.tight_layout()
    path = os.path.join(out_dir, "fraud_breakdown.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=DARK)
    plt.close()
    return path


def plot_monthly_trend(audit_df, out_dir):
    set_chart_style()
    df = audit_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M")
    monthly = df[df["charge_diff_inr"] > 0].groupby("month")["charge_diff_inr"].sum()

    fig, ax = plt.subplots(figsize=(12, 4), facecolor=DARK)
    x = range(len(monthly))
    ax.fill_between(x, monthly.values, alpha=0.2, color=ACCENT)
    ax.plot(x, monthly.values, color=ACCENT, linewidth=2, marker="o", markersize=5)
    ax.set_xticks(x)
    ax.set_xticklabels([str(p) for p in monthly.index], rotation=30, ha="right", fontsize=9)
    ax.set_ylabel("Overcharge Amount (₹)", color=TEXT)
    ax.set_title("Monthly Overcharge Trend", color=TEXT, fontsize=12, fontweight="bold")
    ax.yaxis.grid(True, alpha=0.3)
    ax.set_axisbelow(True)
    for xi, yi in zip(x, monthly.values):
        ax.annotate(f"₹{yi:,.0f}", (xi, yi), textcoords="offset points",
                    xytext=(0, 8), ha="center", fontsize=8, color=TEXT2)
    plt.tight_layout()
    path = os.path.join(out_dir, "monthly_trend.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=DARK)
    plt.close()
    return path


def plot_distance_vs_overcharge(audit_df, out_dir):
    set_chart_style()
    df = audit_df.dropna(subset=["distance_km", "charge_diff_inr"])
    df = df[df["charge_diff_inr"] > 0]

    fig, ax = plt.subplots(figsize=(9, 5), facecolor=DARK)
    couriers = df["courier"].unique()
    palette = {c: col for c, col in zip(couriers, [ACCENT, ACCENT2, ACCENT3])}

    for courier, grp in df.groupby("courier"):
        ax.scatter(grp["distance_km"], grp["charge_diff_inr"],
                   alpha=0.55, s=35, color=palette[courier], label=courier, edgecolors="none")

    ax.set_xlabel("Distance to Customer (km)", color=TEXT)
    ax.set_ylabel("Overcharge Amount (₹)", color=TEXT)
    ax.set_title("Distance vs Overcharge — by Courier", color=TEXT, fontsize=12, fontweight="bold")
    ax.legend(facecolor=CARD, edgecolor=BORDER_C, labelcolor=TEXT)
    ax.yaxis.grid(True, alpha=0.3)
    ax.xaxis.grid(True, alpha=0.3)
    ax.set_axisbelow(True)
    plt.tight_layout()
    path = os.path.join(out_dir, "distance_vs_overcharge.png")
    plt.savefig(path, dpi=150, bbox_inches="tight", facecolor=DARK)
    plt.close()
    return path


def export_excel(audit_df, scorecard_df, top_fraud_df, out_path):
    """Export full audit workbook with multiple sheets"""
    with pd.ExcelWriter(out_path, engine="openpyxl") as writer:
        audit_df.to_excel(writer, sheet_name="Order Audit", index=False)
        scorecard_df.to_excel(writer, sheet_name="Courier Scorecard", index=False)
        top_fraud_df.to_excel(writer, sheet_name="Top Fraud Orders", index=False)

        wb = writer.book
        for ws in wb.worksheets:
            # Header style
            header_fill = PatternFill("solid", fgColor="0D1117")
            header_font = Font(bold=True, color="00E5A0", size=10)
            for cell in ws[1]:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center")
            # Auto-width columns
            for col in ws.columns:
                max_len = max((len(str(c.value)) for c in col if c.value), default=10)
                ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 30)

    print(f"Excel report saved: {out_path}")
    return out_path
