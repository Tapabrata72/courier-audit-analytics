<div align="center">
  <img src="docs/assets/courier-audit-banner.svg" alt="Animated Courier Billing Audit Analytics banner" width="100%" />

  <br />

  [![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
  [![Tests](https://img.shields.io/badge/tests-10%20passed-22c55e)](tests/test_core.py)
  [![Analytics](https://img.shields.io/badge/analytics-Power%20BI%20%7C%20Tableau-f59e0b)](docs/powerbi_tableau_guide.md)
  ![Status](https://img.shields.io/badge/status-portfolio%20project-64748b)

  **An end-to-end analytics system that audits courier invoices, identifies billing anomalies, and prioritizes recoverable revenue for finance and operations teams.**
</div>

---

# Courier Billing Audit Analytics

## What This Project Is

Courier Billing Audit Analytics is a resume-level data analytics project that detects revenue leakage in courier invoices for a B2B ecommerce company.

The project compares internal order data, SKU dimensions, chargeable weight logic, delivery distance, courier zone slabs, and courier invoice charges. It finds where the courier billed more than expected, calculates the recoverable amount, scores suspicious orders, and produces outputs for finance, operations, Power BI, Tableau, Excel, and a web dashboard.

In simple words: this project answers, "Did the courier overcharge us, by how much, why did it happen, and which disputes should we raise first?"

## Why It Stands Out

Most beginner analytics projects stop at charts. This one has a real business workflow:

- It solves a finance and operations problem: invoice leakage.
- It uses Python for data cleaning, reconciliation, geospatial zone mapping, anomaly scoring, and report generation.
- It exports BI-ready star-schema CSV files for Power BI and Tableau.
- It includes a dispute priority queue, not just summary charts.
- It creates Excel reports for business users and a modern animated dashboard for portfolio presentation.
- It has unit tests for the core weight and distance logic.
- It is configurable through `config.yaml`, so courier rates, zone slabs, and anomaly thresholds can be changed.

## Business Problem

Ecommerce companies often pay courier bills based on:

- Chargeable weight: max of dead weight and volumetric weight
- Delivery zone: distance from warehouse to customer pincode
- Courier-specific rate card

If the courier inflates weight or upgrades a zone, the company pays extra. At scale, even small errors become significant revenue leakage.

## Current Sample Results

| Metric | Value |
|---|---:|
| Orders audited | 500 |
| Orders overcharged | 51 |
| Overcharge rate | 10.2% |
| Total recoverable amount | Rs 2,339.43 |
| Weight inflation cases | 89 |
| Zone misclassification cases | 51 |
| Annualized recovery at 10k orders/month | About Rs 5.6 lakh |

## Project Architecture

```text
courier-audit/
  config.yaml                         # Rate cards, zone slabs, thresholds
  main.py                             # End-to-end pipeline runner
  requirements.txt                    # Python dependencies
  data/
    raw/                              # Source order, SKU, pincode, invoice data
    outputs/                          # Excel and audit CSV outputs
    bi/                               # Power BI / Tableau ready marts
  dashboard/
    index.html                        # Animated analytics dashboard
    screenshots/                      # Static chart exports
  docs/
    powerbi_tableau_guide.md          # BI dashboard build guide
  src/
    weight_engine.py                  # Dead, volumetric, chargeable weight logic
    zone_mapper.py                    # Distance and delivery zone classification
    anomaly_scorer.py                 # IQR and Z-score anomaly scoring
    report_generator.py               # Excel and chart generation
    bi_exporter.py                    # BI-ready data mart exporter
  tests/
    test_core.py                      # Unit tests
```

## Features Added for Resume-Level Analytics

- BI-ready CSV exports in `data/bi/`
- Fact table: `fact_courier_audit.csv`
- Dimensions: `dim_courier.csv`, `dim_city.csv`, `dim_date.csv`
- KPI table: `kpi_summary.csv`
- Dispute table: `dispute_queue.csv`
- Data dictionary for BI fields
- Power BI and Tableau dashboard guide
- Animated light-blue dashboard with filters, KPIs, multicolor charts, dispute queue, and operational workflow

## How To Run Locally On Your Laptop

Open PowerShell in the project folder:

```powershell
cd C:\Users\KIIT\OneDrive\Desktop\courier-audit
```

Install Python 3.11 or Python 3.12 first. This project uses analytics packages such as pandas and scipy; they are safest on Python 3.11/3.12. Python 3.14 may try to compile pandas from source and fail on Windows.

Create and activate a virtual environment with Python 3.11 or 3.12:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If `py -3.12` is not available, install Python 3.12 from python.org, then run the command again.

Install dependencies:

```powershell
pip install -r requirements.txt
```

Run the full analytics pipeline:

```powershell
python main.py
```

Run tests:

```powershell
python -m pytest tests -v
```

Open the animated dashboard:

```powershell
start dashboard\index.html
```

## Power BI Usage

1. Open Power BI Desktop.
2. Select `Get Data -> Text/CSV`.
3. Load all files from `data/bi/`.
4. Use `fact_courier_audit.csv` as the main fact table.
5. Build relationships:
   - `fact_courier_audit[courier]` to `dim_courier[courier]`
   - `fact_courier_audit[customer_city]` to `dim_city[customer_city]`
   - `fact_courier_audit[date]` to `dim_date[date]`
6. Create KPI cards, trend charts, courier comparison, fraud breakdown, city leakage heat list, and dispute queue.

## Tableau Usage

1. Open Tableau Desktop or Tableau Public.
2. Connect to `data/bi/fact_courier_audit.csv`.
3. Add `dim_courier.csv`, `dim_city.csv`, and `dim_date.csv` as related tables.
4. Create sheets for executive KPIs, courier risk, monthly leakage, fraud type, city leakage, and top dispute orders.
5. Combine sheets into an executive dashboard.

## Recommended Resume Bullet

Built an end-to-end courier invoice audit analytics system using Python, pandas, geospatial distance logic, anomaly scoring, Excel reporting, Power BI/Tableau-ready data marts, and an interactive dashboard to detect Rs 2,339 leakage across 500 orders and project Rs 5.6 lakh annual recovery at scale.
