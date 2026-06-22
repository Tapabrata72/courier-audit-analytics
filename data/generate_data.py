"""
Generate realistic synthetic data for courier billing audit.
Includes deliberate overcharges and zone misclassifications.
"""
import pandas as pd
import numpy as np
import random
import os

np.random.seed(42)
random.seed(42)

CITIES = [
    ("Mumbai",     19.0760, 72.8777, "400001"),
    ("Delhi",      28.6139, 77.2090, "110001"),
    ("Bengaluru",  12.9716, 77.5946, "560001"),
    ("Chennai",    13.0827, 80.2707, "600001"),
    ("Hyderabad",  17.3850, 78.4867, "500001"),
    ("Kolkata",    22.5726, 88.3639, "700001"),
    ("Pune",       18.5204, 73.8567, "411001"),
    ("Ahmedabad",  23.0225, 72.5714, "380001"),
    ("Jaipur",     26.9124, 75.7873, "302001"),
    ("Surat",      21.1702, 72.8311, "395001"),
    ("Lucknow",    26.8467, 80.9462, "226001"),
    ("Kanpur",     26.4499, 80.3319, "208001"),
    ("Nagpur",     21.1458, 79.0882, "440001"),
    ("Indore",     22.7196, 75.8577, "452001"),
    ("Bhopal",     23.2599, 77.4126, "462001"),
    ("Visakhapatnam", 17.6868, 83.2185, "530001"),
    ("Patna",      25.5941, 85.1376, "800001"),
    ("Vadodara",   22.3072, 73.1812, "390001"),
    ("Ghaziabad",  28.6692, 77.4538, "201001"),
    ("Coimbatore", 11.0168, 76.9558, "641001"),
]

COURIERS = ["BlueDart", "Delhivery", "Ekart"]
WAREHOUSE_CITY = ("Mumbai", 19.0760, 72.8777)

PRODUCTS = [
    ("SHOE-001", "Running Shoes", 0.8, 30, 20, 12),
    ("SHIRT-002", "Cotton Shirt", 0.3, 35, 25, 5),
    ("LAPTOP-003", "Laptop 15in", 2.5, 38, 28, 8),
    ("BOOK-004", "Textbook", 0.6, 22, 17, 4),
    ("WATCH-005", "Smart Watch", 0.4, 18, 15, 10),
    ("JEANS-006", "Denim Jeans", 0.7, 30, 22, 6),
    ("PHONE-007", "Smartphone", 0.4, 16, 9, 8),
    ("BOTTLE-008", "Water Bottle", 0.5, 25, 8, 28),
    ("HEADPH-009", "Headphones", 0.35, 22, 18, 10),
    ("JACKET-010", "Winter Jacket", 1.2, 55, 40, 15),
]

def generate_orders(n=500):
    rows = []
    for i in range(n):
        oid = f"ORD-{10000+i}"
        product = random.choice(PRODUCTS)
        city_info = random.choice(CITIES)
        courier = random.choice(COURIERS)
        qty = random.randint(1, 3)
        date = pd.Timestamp("2024-01-01") + pd.Timedelta(days=random.randint(0, 180))
        rows.append({
            "order_id": oid,
            "date": date.strftime("%Y-%m-%d"),
            "sku": product[0],
            "qty": qty,
            "customer_city": city_info[0],
            "customer_pincode": city_info[3],
            "customer_lat": city_info[1] + np.random.normal(0, 0.02),
            "customer_lon": city_info[2] + np.random.normal(0, 0.02),
            "courier": courier,
        })
    return pd.DataFrame(rows)

def generate_sku_master():
    rows = []
    for p in PRODUCTS:
        rows.append({
            "sku": p[0],
            "product_name": p[1],
            "weight_kg": p[2],
            "length_cm": p[3],
            "breadth_cm": p[4],
            "height_cm": p[5],
            "unit_price_inr": round(p[2] * 500 + random.uniform(200, 1500), 2),
        })
    return pd.DataFrame(rows)

def generate_pincode_zones():
    rows = []
    for city in CITIES:
        rows.append({
            "pincode": city[3],
            "city": city[0],
            "latitude": city[1],
            "longitude": city[2],
        })
    return pd.DataFrame(rows)

def compute_real_zone(dist_km):
    if dist_km < 250: return "A"
    elif dist_km < 500: return "B"
    elif dist_km < 750: return "C"
    elif dist_km < 1000: return "D"
    else: return "E"

def zone_to_level(z):
    return {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5}[z]

def level_to_zone(l):
    return {1: "A", 2: "B", 3: "C", 4: "D", 5: "E"}[max(1, min(5, l))]

RATES = {
    "BlueDart":  {"A": (45,15), "B": (55,18), "C": (65,22), "D": (80,28), "E": (100,35)},
    "Delhivery": {"A": (40,14), "B": (50,16), "C": (60,20), "D": (75,26), "E": (95,32)},
    "Ekart":     {"A": (38,13), "B": (48,15), "C": (58,19), "D": (72,24), "E": (90,30)},
}

def calc_charge(courier, zone, chargeable_kg):
    base, extra = RATES[courier][zone]
    slabs = max(0, (chargeable_kg - 0.5) / 0.5)
    return round(base + slabs * extra, 2)

from haversine import haversine, Unit

def generate_courier_invoice(orders, sku_master):
    sku_map = sku_master.set_index("sku").to_dict("index")
    wh_coord = (WAREHOUSE_CITY[1], WAREHOUSE_CITY[2])
    rows = []
    for _, row in orders.iterrows():
        p = sku_map[row["sku"]]
        dead_wt = round(p["weight_kg"] * row["qty"], 3)
        vol_wt  = round((p["length_cm"] * p["breadth_cm"] * p["height_cm"] * row["qty"]) / 5000, 3)
        actual_chargeable = max(dead_wt, vol_wt)
        cust_coord = (row["customer_lat"], row["customer_lon"])
        dist_km = haversine(wh_coord, cust_coord, unit=Unit.KILOMETERS)
        real_zone = compute_real_zone(dist_km)
        real_charge = calc_charge(row["courier"], real_zone, actual_chargeable)

        # Inject fraud: ~25% of orders have overcharges
        fraud_type = None
        invoiced_weight = actual_chargeable
        invoiced_zone = real_zone

        r = random.random()
        if r < 0.10:
            # Weight inflation (round up aggressively)
            invoiced_weight = round(actual_chargeable + random.uniform(0.25, 0.75), 2)
            fraud_type = "weight_inflation"
        elif r < 0.18:
            # Zone upgrade fraud
            new_level = zone_to_level(real_zone) + 1
            invoiced_zone = level_to_zone(new_level)
            fraud_type = "zone_upgrade"
        elif r < 0.25:
            # Both
            invoiced_weight = round(actual_chargeable + random.uniform(0.1, 0.4), 2)
            new_level = zone_to_level(real_zone) + 1
            invoiced_zone = level_to_zone(new_level)
            fraud_type = "weight_and_zone"

        invoiced_charge = calc_charge(row["courier"], invoiced_zone, invoiced_weight)

        rows.append({
            "order_id": row["order_id"],
            "courier": row["courier"],
            "courier_awb": f"AWB{random.randint(100000000, 999999999)}",
            "invoiced_weight_kg": invoiced_weight,
            "invoiced_zone": invoiced_zone,
            "invoiced_charge_inr": invoiced_charge,
            "actual_dead_weight_kg": dead_wt,
            "actual_vol_weight_kg": vol_wt,
            "actual_chargeable_kg": actual_chargeable,
            "real_zone": real_zone,
            "real_charge_inr": real_charge,
            "distance_km": round(dist_km, 2),
            "_fraud_type": fraud_type,  # hidden truth for validation
        })
    return pd.DataFrame(rows)

if __name__ == "__main__":
    import os; out = "data/raw"; os.makedirs(out, exist_ok=True)
    orders = generate_orders(500)
    sku = generate_sku_master()
    pincodes = generate_pincode_zones()
    invoice = generate_courier_invoice(orders, sku)

    orders.drop(columns=["customer_lat", "customer_lon"]).to_csv(f"{out}/order_report.csv", index=False)
    sku.to_csv(f"{out}/sku_master.csv", index=False)
    pincodes.to_csv(f"{out}/pincode_zones.csv", index=False)
    invoice.drop(columns=["actual_dead_weight_kg","actual_vol_weight_kg","actual_chargeable_kg","real_zone","real_charge_inr","distance_km","_fraud_type"]).to_csv(f"{out}/courier_invoice.csv", index=False)

    # Save ground truth for testing
    invoice.to_csv(f"{out}/ground_truth.csv", index=False)

    print(f"Generated {len(orders)} orders")
    print(f"Fraud injected: {invoice['_fraud_type'].notna().sum()} orders ({invoice['_fraud_type'].notna().mean()*100:.1f}%)")
    print("Data saved to data/raw/")
