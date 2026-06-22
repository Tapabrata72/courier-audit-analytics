# Power BI and Tableau Dashboard Guide

## Dashboard Goal

Build an executive analytics dashboard that shows courier invoice leakage, explains why it happened, and prioritizes disputes for recovery.

Recommended dashboard title:

**Courier Billing Audit: Revenue Leakage and Dispute Analytics**

## BI Data Model

Use the files generated in `data/bi/`.

### Main Fact Table

`fact_courier_audit.csv`

Grain: one row per order.

Important fields:

- `order_id`
- `date`, `month`, `quarter`, `year`
- `courier`
- `customer_city`
- `distance_km`
- `correct_zone`
- `invoiced_zone`
- `zone_upgraded`
- `weight_basis`
- `chargeable_weight_kg`
- `invoiced_weight_kg`
- `weight_diff_kg`
- `expected_charge_inr`
- `invoiced_charge_inr`
- `charge_diff_inr`
- `charge_overcharged`
- `fraud_type`
- `recovery_priority`
- `anomaly_score`

### Dimension Tables

- `dim_courier.csv`: courier risk, overcharge rate, total recoverable amount
- `dim_city.csv`: city-level recovery and overcharge rate
- `dim_date.csv`: date/month/quarter trend table

### Support Tables

- `kpi_summary.csv`: executive summary metrics
- `dispute_queue.csv`: top orders ready for dispute
- `data_dictionary.csv`: business definitions

## Power BI Relationships

Create these relationships:

| From | To | Cardinality |
|---|---|---|
| fact_courier_audit[courier] | dim_courier[courier] | Many to one |
| fact_courier_audit[customer_city] | dim_city[customer_city] | Many to one |
| fact_courier_audit[date] | dim_date[date] | Many to one |

If Power BI warns about duplicate city rows because of pincode, use `customer_city` from the fact table directly in visuals or create a city-pincode key.

## Recommended Power BI DAX Measures

```DAX
Total Orders = COUNTROWS(fact_courier_audit)

Overcharged Orders =
CALCULATE(
    COUNTROWS(fact_courier_audit),
    fact_courier_audit[charge_overcharged] = TRUE()
)

Overcharge Rate % =
DIVIDE([Overcharged Orders], [Total Orders]) * 100

Total Recoverable INR =
SUMX(
    FILTER(fact_courier_audit, fact_courier_audit[charge_diff_inr] > 0),
    fact_courier_audit[charge_diff_inr]
)

Average Dispute Value =
DIVIDE([Total Recoverable INR], [Overcharged Orders])

Annualized Recovery at 10k Orders/Month =
DIVIDE([Total Recoverable INR], [Total Orders]) * 10000 * 12

Weight Inflation Cases =
CALCULATE(
    COUNTROWS(fact_courier_audit),
    fact_courier_audit[weight_overcharged] = TRUE()
)

Zone Upgrade Cases =
CALCULATE(
    COUNTROWS(fact_courier_audit),
    fact_courier_audit[zone_upgraded] = TRUE()
)
```

## Dashboard Page 1: Executive Overview

Purpose: show the business impact in 10 seconds.

Recommended visuals:

- KPI card: Total Recoverable INR
- KPI card: Overcharged Orders
- KPI card: Overcharge Rate %
- KPI card: Annualized Recovery at 10k Orders/Month
- Line chart: Recoverable amount by month
- Bar chart: Recoverable amount by courier
- Donut chart: Fraud type mix
- Slicer: Courier
- Slicer: Month or Quarter

Key insight to write:

> The audit detected invoice leakage across 10.2% of orders, with BlueDart contributing the highest recoverable amount.

## Dashboard Page 2: Courier Performance

Purpose: compare courier partners and identify the worst billing risk.

Recommended visuals:

- Matrix: courier, orders, overcharged orders, rate, zone upgrades, weight inflations, recoverable amount, risk grade
- Combo chart: recoverable amount and overcharge rate by courier
- Stacked bar: fraud type by courier
- Scatter chart: anomaly score vs recoverable amount

Key insight to write:

> Courier risk is not only about order volume. A courier with fewer orders may still cause higher leakage if overcharge value per dispute is high.

## Dashboard Page 3: Geographic Leakage

Purpose: find city and distance patterns.

Recommended visuals:

- Bar chart: top cities by recoverable amount
- Map visual: customer city or pincode
- Scatter chart: distance vs overcharge amount
- Table: city, pincode, orders, overcharge rate, recoverable amount

Key insight to write:

> Long-haul lanes and zone-boundary destinations are strong candidates for zone misclassification checks.

## Dashboard Page 4: Dispute Queue

Purpose: make the dashboard operational, not just descriptive.

Recommended visuals:

- Table: order ID, courier, city, expected charge, invoiced charge, recoverable amount, fraud type, anomaly score
- Slicer: recovery priority
- Slicer: fraud type
- KPI card: dispute-ready orders
- KPI card: expected first-pass recovery

Key insight to write:

> Finance teams should start with critical-priority orders because they combine high recoverable value and strong anomaly evidence.

## Tableau Build Notes

In Tableau, create these calculated fields:

```text
Recoverable INR
IF [charge_diff_inr] > 0 THEN [charge_diff_inr] ELSE 0 END
```

```text
Overcharged Order Flag
IF [charge_overcharged] = "True" THEN 1 ELSE 0 END
```

```text
Overcharge Rate
SUM([Overcharged Order Flag]) / COUNTD([order_id])
```

```text
Annualized Recovery
SUM([Recoverable INR]) / COUNTD([order_id]) * 10000 * 12
```

Suggested Tableau sheets:

- KPI Overview
- Monthly Leakage
- Courier Risk Matrix
- Fraud Type Breakdown
- City Leakage Ranking
- Dispute Queue

## What To Show In A Resume Or Interview

Talk through the project like this:

1. I identified a real business leakage problem in courier billing.
2. I built a Python pipeline to reconcile expected and invoiced charges.
3. I used weight logic, volumetric weight, pincode distance, and zone slabs.
4. I added anomaly scoring to prioritize suspicious orders.
5. I exported BI-ready fact and dimension tables.
6. I built executive, courier, geographic, and dispute dashboards.
7. I turned insights into an operational dispute queue.

