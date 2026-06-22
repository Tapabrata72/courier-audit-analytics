"""
Zone Mapper
Computes actual distance from warehouse to customer
and determines correct delivery zone per rate card slabs.
"""
import pandas as pd
import yaml
from haversine import haversine, Unit

WAREHOUSE = {
    "name": "Mumbai Central Warehouse",
    "lat": 19.0760,
    "lon": 72.8777,
}

def load_config(path="config.yaml"):
    with open(path) as f:
        return yaml.safe_load(f)

def get_distance_km(cust_lat, cust_lon, wh_lat=None, wh_lon=None):
    """Haversine distance between warehouse and customer"""
    wlat = wh_lat or WAREHOUSE["lat"]
    wlon = wh_lon or WAREHOUSE["lon"]
    return round(haversine((wlat, wlon), (cust_lat, cust_lon), unit=Unit.KILOMETERS), 2)

def classify_zone(dist_km, slabs):
    """Map distance to zone letter based on config slabs"""
    for zone, bounds in slabs.items():
        if bounds["min_km"] <= dist_km < bounds["max_km"]:
            return zone
    return "E"

def map_zones(orders_df, pincodes_df, invoice_df, config=None):
    """
    For each order: compute actual distance → correct zone → expected charge.
    Returns DataFrame with zone audit columns.
    """
    if config is None:
        config = load_config()

    slabs = config["zone_distance_slabs"]
    rates_by_courier = {c["name"]: c["zones"] for c in config["couriers"]}
    tol = config["discrepancy_thresholds"]["charge_tolerance_inr"]

    pincode_map = pincodes_df.set_index("pincode").to_dict("index")

    records = []
    for _, order in orders_df.iterrows():
        pin = order["customer_pincode"]
        if pin not in pincode_map:
            continue

        city_data = pincode_map[pin]
        dist_km = get_distance_km(city_data["latitude"], city_data["longitude"])
        correct_zone = classify_zone(dist_km, slabs)

        inv_rows = invoice_df[invoice_df["order_id"] == order["order_id"]]
        if inv_rows.empty:
            continue
        inv = inv_rows.iloc[0]

        courier = inv["courier"]
        invoiced_zone = inv["invoiced_zone"]
        invoiced_charge = inv["invoiced_charge_inr"]
        invoiced_wt = inv["invoiced_weight_kg"]

        # Expected charge at correct zone
        if courier in rates_by_courier and correct_zone in rates_by_courier[courier]:
            rate_info = rates_by_courier[courier][correct_zone]
            base = rate_info["base_rate"]
            extra = rate_info["additional_rate_per_500g"]
            slabs_count = max(0, (invoiced_wt - 0.5) / 0.5)
            expected_charge = round(base + slabs_count * extra, 2)
        else:
            expected_charge = None

        charge_diff = round(invoiced_charge - expected_charge, 2) if expected_charge else None
        zone_upgraded = (invoiced_zone != correct_zone) and (
            ord(invoiced_zone) > ord(correct_zone)
        )
        charge_overcharged = (charge_diff or 0) > tol

        records.append({
            "order_id": order["order_id"],
            "courier": courier,
            "customer_city": city_data["city"],
            "customer_pincode": pin,
            "distance_km": dist_km,
            "correct_zone": correct_zone,
            "invoiced_zone": invoiced_zone,
            "zone_upgraded": zone_upgraded,
            "expected_charge_inr": expected_charge,
            "invoiced_charge_inr": invoiced_charge,
            "charge_diff_inr": charge_diff,
            "charge_overcharged": charge_overcharged,
        })

    return pd.DataFrame(records)


def zone_summary(zone_df):
    grp = zone_df.groupby("courier")
    return pd.DataFrame({
        "total_orders": grp.size(),
        "zone_misclassified": grp["zone_upgraded"].sum(),
        "zone_misclassification_rate_pct": (grp["zone_upgraded"].mean() * 100).round(1),
        "total_overcharge_inr": grp["charge_diff_inr"].apply(lambda x: x[x > 0].sum()).round(2),
        "avg_overcharge_inr": grp["charge_diff_inr"].apply(lambda x: x[x > 0].mean()).round(2),
    }).reset_index()
