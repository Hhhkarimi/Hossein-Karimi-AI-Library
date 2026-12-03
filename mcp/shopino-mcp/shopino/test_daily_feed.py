import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from daily_feed import read_batch


class DailyFeedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.file = Path(self.temp.name) / "offers.json"
        self.now = datetime(2026, 12, 3, 16, tzinfo=timezone.utc)
        self.item = dict(product_id="5", title="Example", shop="Example", reference_toman=1000,
                         offer_toman=600, product_url="https://shopino.app/product/5",
                         photo_url="https://cdn.shopino.app/example.jpg",
                         photo_source_url="https://shopino.app/product/5", flash_sale=False)

    def batch(self, stamp, items):
        self.file.write_text(json.dumps(dict(checked_at=stamp.isoformat(), items=items)), encoding="utf-8")
        return read_batch(self.file, self.now)

    def test_real_discount(self):
        result = self.batch(self.now, [self.item])
        self.assertEqual(result[0]["advertised_discount"]["saving_toman"], 400)

    def test_reject_stale_future_low_discount_and_mismatched_images(self):
        for minutes in (-121, 1):
            with self.assertRaises(ValueError):
                self.batch(self.now + timedelta(minutes=minutes), [self.item])
        for changes in ({"offer_toman": 701}, {"product_url":"https://shopino.app/product/6"},
                        {"photo_url":"https://cdn.shopino.app.example.org/a.jpg"}):
            with self.assertRaises(ValueError):
                self.batch(self.now, [dict(self.item, **changes)])

    def test_empty_batch_is_valid(self):
        self.assertEqual(self.batch(self.now, []), [])
