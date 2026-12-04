import io
import json
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image

from daily_feed import advertised
from digest_bundle import TEHRAN, dispatch_inputs, read_workflow_bundle


class DigestBundleTests(unittest.TestCase):
    def test_round_trip_accepts_fresh_jpeg_and_rejects_stale_bundle(self):
        image = io.BytesIO()
        with Image.new("RGB", (800, 600), "navy") as sample:
            sample.save(image, "JPEG")
        offer = dict(id="11", title="کیف", shop="نمونه", url="https://shopino.app/product/11",
                     photo="https://cdn.shopino.app/item.jpg", flash_sale=False,
                     advertised_discount=advertised({"price": 1000000, "discounted_price": 600000}))
        now = datetime.now(TEHRAN)
        inputs = dispatch_inputs([offer], [image.getvalue()], now, publish=False)
        self.assertEqual(inputs["publish"], "false")
        with tempfile.TemporaryDirectory() as temp_dir:
            event = Path(temp_dir) / "event.json"
            event.write_text(json.dumps({"inputs": inputs}), encoding="utf-8")
            offers, photos = read_workflow_bundle(event)
            self.assertEqual(offers, [offer])
            with Image.open(io.BytesIO(photos[0])) as actual:
                self.assertEqual(actual.size, (480, 360))

            bundle = json.loads(inputs["bundle"])
            bundle["checked_at"] = (now - timedelta(hours=3)).isoformat()
            inputs["bundle"] = json.dumps(bundle)
            event.write_text(json.dumps({"inputs": inputs}), encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "evidence expired"):
                read_workflow_bundle(event)
