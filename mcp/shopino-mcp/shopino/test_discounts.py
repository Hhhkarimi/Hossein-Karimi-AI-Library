import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import server
from discounts import advertised, observe


class DiscountTests(unittest.TestCase):
    def test_invalid_claims(self):
        for before, after in [(0, 40), (100, 0), (100, 101), (100, 100), (100, True)]:
            self.assertIsNone(advertised({"price": before, "discounted_price": after}))

    def test_special_sale_filters_and_duplicate(self):
        item = {"id": 5, "in_stock": True, "price": 1000, "discounted_price": 400}
        sections = [{"products": [item]},
                    {"flash_sale": True, "ends_at": "2099-01-01T10:00:00Z",
                     "products": [item, dict(item, id=6, in_stock=False)]},
                    {"flash_sale": True, "ends_at": "2000-01-01T10:00:00Z", "products": [dict(item, id=7)]}]
        with patch.object(server, "fetch", return_value=(sections, "now")):
            result = server.deals(flash_only=True, max_price_toman=450)
            self.assertEqual(len(server.deals()["items"]), 1)
            self.assertFalse(server.deals(min_percent=61)["items"])
            self.assertFalse(server.deals(min_saving_toman=601)["items"])
        self.assertEqual([x["id"] for x in result["items"]], ["5"])
        self.assertEqual(result["items"][0]["advertised_discount"]["percent"], 60)

    def test_history_is_independent_of_claimed_reference(self):
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {
                "SHOPINO_HISTORY_DB": str(Path(folder)/"prices.sqlite")}):
            for day, low in [("2026-10-01", 10000), ("2026-11-25", 150),
                             ("2026-11-25", 100), ("2026-11-26", 100), ("2026-11-27", 110)]:
                observe("a", low, day, 30)
            result = observe("a", 70, "2026-12-01", 30)
            self.assertEqual((result["status"], result["prior_days"], result["drop_percent"]),
                             ("observed_drop", 3, 30))
            self.assertEqual(observe("a", 90, "2026-12-01", 30)["status"], "below_threshold")
            self.assertEqual(observe("b", 50, "2026-12-01", 30)["status"], "insufficient_history")

    def test_variant_review(self):
        row = {"id": 1, "shop": {"id": 3}, "variations": [
            {"id": 7, "price": 120, "discounted_price": 80, "stock_quantity": 2}]}
        with patch.object(server, "fetch", return_value=(row, "2026-12-01")), patch.object(server, "observe") as obs:
            with self.assertRaises(server.PublicDataError):
                server.verify_discount("1")
            result = server.verify_discount("1", "7")
            obs.assert_called_once_with('["3", "1", "7"]', 80, "2026-12-01", 30)
            self.assertEqual(result["advertised_discount"]["saving_toman"], 40)
