"""
Main Pipeline
Run the complete courier billing audit end-to-end.
Usage: python main.py
"""
import os
import sys
import subprocess
import pandas as pd
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

console = Console()

def run_pipeline():
    console.print(Panel.fit(
        "[bold green]Courier Billing Audit System[/bold green]\n"
        "[dim]B2B E-commerce Revenue Leakage Detection[/dim]",
        border_style="green"
    ))

    # Step 0: Generate data
    console.print("\n[cyan]Generating synthetic order data...[/cyan]")
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    subprocess.run([sys.executable, "data/generate_data.py"], check=True, capture_output=True)
    console.print("[green]Data generation complete.[/green]")

    # Step 1: Load data
    console.print("\n[cyan]Loading raw datasets...[/cyan]")
    orders  = pd.read_csv("data/raw/order_report.csv")
    sku     = pd.read_csv("data/raw/sku_master.csv")
    pincodes= pd.read_csv("data/raw/pincode_zones.csv")
    invoice = pd.read_csv("data/raw/courier_invoice.csv")
    # Add lat/lon from pincodes to orders
    pin_geo = pincodes.set_index("pincode")[["latitude","longitude"]].to_dict("index")
    orders["customer_lat"] = orders["customer_pincode"].map(lambda p: pin_geo.get(p, {}).get("latitude"))
    orders["customer_lon"] = orders["customer_pincode"].map(lambda p: pin_geo.get(p, {}).get("longitude"))

    console.print(f"  Orders: [bold]{len(orders)}[/bold]  |  SKUs: [bold]{len(sku)}[/bold]  |  Invoice rows: [bold]{len(invoice)}[/bold]")

    # Step 2: Weight reconciliation
    console.print("\n[cyan]Running weight reconciliation...[/cyan]")
    from src.weight_engine import reconcile_weights, weight_summary
    weight_df = reconcile_weights(orders, sku, invoice)
    w_sum = weight_summary(weight_df)

    # Step 3: Zone audit
    console.print("[cyan]Running zone & rate audit...[/cyan]")
    from src.zone_mapper import map_zones, zone_summary
    zone_df = map_zones(orders, pincodes, invoice)
    z_sum = zone_summary(zone_df)

    # Step 4: Merge & score anomalies
    console.print("[cyan]Scoring anomalies...[/cyan]")
    from src.anomaly_scorer import flag_anomalies, courier_scorecard, top_fraudulent_orders

    audit = zone_df.merge(
        weight_df[["order_id","dead_weight_kg","vol_weight_kg","chargeable_weight_kg",
                   "weight_basis","invoiced_weight_kg","weight_diff_kg","weight_overcharged"]],
        on="order_id", how="left"
    )
    audit = audit.merge(orders[["order_id","date","sku","qty"]], on="order_id", how="left")
    audit = flag_anomalies(audit)
    audit.to_csv("data/outputs/order_level_audit.csv", index=False)

    scorecard = courier_scorecard(audit)
    scorecard.to_csv("data/outputs/courier_scorecard.csv", index=False)

    top_fraud = top_fraudulent_orders(audit)
    top_fraud.to_csv("data/outputs/discrepancy_summary.csv", index=False)

    # Step 5: Generate reports & charts
    console.print("[cyan]Generating charts and Excel report...[/cyan]")
    from src.report_generator import (plot_overcharge_by_courier, plot_fraud_breakdown,
                                       plot_monthly_trend, plot_distance_vs_overcharge,
                                       export_excel)

    os.makedirs("dashboard/screenshots", exist_ok=True)
    plot_overcharge_by_courier(scorecard, "dashboard/screenshots")
    plot_fraud_breakdown(audit, "dashboard/screenshots")
    plot_monthly_trend(audit, "dashboard/screenshots")
    plot_distance_vs_overcharge(audit, "dashboard/screenshots")
    export_excel(audit, scorecard, top_fraud, "data/outputs/courier_audit_report.xlsx")

    from src.bi_exporter import export_bi_marts
    export_bi_marts(audit, scorecard, "data/bi")

    # Summary print
    total_overcharge = audit[audit["charge_diff_inr"] > 0]["charge_diff_inr"].sum()
    overcharged_orders = audit["charge_overcharged"].sum() if "charge_overcharged" in audit.columns else 0

    console.print(Panel.fit(
        f"[bold]Total Orders Analysed:[/bold] {len(audit)}\n"
        f"[bold red]Orders Overcharged:[/bold red] {int(overcharged_orders)} "
        f"({int(overcharged_orders)/len(audit)*100:.1f}%)\n"
        f"[bold red]Total Recoverable Amount:[/bold red] Rs {total_overcharge:,.2f}\n"
        f"[bold green]Report:[/bold green] data/outputs/courier_audit_report.xlsx",
        title="[bold green]Audit Complete[/bold green]",
        border_style="green"
    ))

    # Scorecard table
    table = Table(title="Courier Risk Scorecard", box=box.ROUNDED,
                  border_style="dim", header_style="bold cyan")
    for col in ["courier","total_orders","overcharged_orders","overcharge_rate_pct",
                "zone_misclassifications","weight_inflations","total_overcharge_inr","risk_grade"]:
        table.add_column(col.replace("_"," ").title())
    for _, row in scorecard.iterrows():
        grade = str(row["risk_grade"])
        grade_color = "red" if "Critical" in grade else "yellow" if "High" in grade else "green"
        table.add_row(
            str(row["courier"]),
            str(int(row["total_orders"])),
            str(int(row["overcharged_orders"])),
            f"{row['overcharge_rate_pct']:.1f}%",
            str(int(row["zone_misclassifications"])),
            str(int(row["weight_inflations"])),
            f"Rs {row['total_overcharge_inr']:,.2f}",
            f"[{grade_color}]{grade}[/{grade_color}]",
        )
    console.print(table)
    console.print("\n[dim]Charts saved to dashboard/screenshots/[/dim]")
    console.print("[dim]BI-ready CSV marts saved to data/bi/[/dim]")

if __name__ == "__main__":
    run_pipeline()
