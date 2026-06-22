"""Unit tests for weight_engine and zone_mapper"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import pytest
import pandas as pd
from src.weight_engine import (compute_dead_weight, compute_volumetric_weight,
                                compute_chargeable_weight, reconcile_weights)
from src.zone_mapper import get_distance_km, classify_zone


class TestWeightEngine:

    def test_dead_weight_single_unit(self):
        assert compute_dead_weight(0.8, 1) == 0.8

    def test_dead_weight_multi_unit(self):
        assert compute_dead_weight(0.8, 3) == 2.4

    def test_volumetric_weight_standard(self):
        # 30x20x12 at qty=1, divisor 5000
        vw = compute_volumetric_weight(30, 20, 12, 1, 5000)
        assert vw == pytest.approx(1.44, abs=0.001)

    def test_chargeable_is_max(self):
        assert compute_chargeable_weight(0.5, 0.8) == 0.8
        assert compute_chargeable_weight(1.2, 0.3) == 1.2

    def test_chargeable_tie(self):
        assert compute_chargeable_weight(0.5, 0.5) == 0.5

    def test_reconcile_flags_overcharge(self):
        orders = pd.DataFrame([{
            "order_id": "T001", "sku": "SKU-A", "qty": 1,
            "courier": "BlueDart", "date": "2024-01-01",
            "customer_lat": 19.0, "customer_lon": 72.8
        }])
        sku = pd.DataFrame([{
            "sku": "SKU-A", "product_name": "Test", "weight_kg": 0.5,
            "length_cm": 20, "breadth_cm": 15, "height_cm": 10, "unit_price_inr": 500
        }])
        invoice = pd.DataFrame([{
            "order_id": "T001", "courier": "BlueDart",
            "invoiced_weight_kg": 1.5,  # inflated
            "invoiced_zone": "A", "invoiced_charge_inr": 100
        }])
        result = reconcile_weights(orders, sku, invoice)
        assert len(result) == 1
        assert result.iloc[0]["weight_overcharged"] == True
        assert result.iloc[0]["weight_diff_kg"] > 0


class TestZoneMapper:

    def test_distance_same_city(self):
        d = get_distance_km(19.0760, 72.8777)  # Mumbai to Mumbai
        assert d < 5  # should be near 0

    def test_distance_mumbai_delhi(self):
        d = get_distance_km(28.6139, 77.2090)  # Mumbai warehouse to Delhi
        assert 1100 < d < 1500

    def test_zone_classification_a(self):
        slabs = {
            "A": {"min_km": 0, "max_km": 250},
            "B": {"min_km": 250, "max_km": 500},
            "C": {"min_km": 500, "max_km": 750},
        }
        assert classify_zone(100, slabs) == "A"
        assert classify_zone(300, slabs) == "B"
        assert classify_zone(600, slabs) == "C"

    def test_zone_boundary_exact(self):
        slabs = {
            "A": {"min_km": 0, "max_km": 250},
            "B": {"min_km": 250, "max_km": 500},
        }
        # 250 should fall in B (250 >= 250)
        assert classify_zone(250, slabs) == "B"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
