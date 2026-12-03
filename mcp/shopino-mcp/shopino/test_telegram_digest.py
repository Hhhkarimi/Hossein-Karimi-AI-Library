import unittest
from unittest.mock import patch

import telegram_digest as digest


class DigestTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(id=11, title="کیف <مدل یک>", shop={"title":"نمونه"}, in_stock=True,
                        price=1000000, discounted_price=600000,
                        medias=[{"url":"https://cdn.shopino.app/item.jpg"}])
        self.card = dict(id="11", url="https://shopino.app/product/11", shop="نمونه", flash_sale=True,
                         advertised_discount=digest.advertised(self.row))

    def test_confirm_detail_and_format_photo(self):
        with patch.object(digest, "deals", return_value={"items":[self.card]}), patch.object(
                digest, "fetch", return_value=(self.row, "now")):
            items = digest.shortlist()
        method, payload = digest.telegram_post(items, "2026-12-03", "@example")
        self.assertEqual(method, "sendPhoto")
        self.assertIn("۶۰۰٬۰۰۰", payload["caption"])
        self.assertIn("&lt;مدل یک&gt;", payload["caption"])
        self.assertIn(self.card["url"], payload["caption"])
        method, payload = digest.telegram_post(items * 2, "2026-12-03", "@example")
        self.assertEqual(method, "sendMediaGroup")
        self.assertEqual(len(payload["media"]), 2)

    def test_exclude_changed_unavailable_or_missing_photo(self):
        for changes in ({"discounted_price":500000}, {"in_stock":False}, {"medias":[]},
                        {"medias":[{"url":"https://example.com/image.jpg"}]}):
            with self.subTest(changes=changes), patch.object(digest, "deals", return_value={"items":[self.card]}), patch.object(
                    digest, "fetch", return_value=(dict(self.row, **changes), "now")):
                self.assertEqual(digest.shortlist(), [])
