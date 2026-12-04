import json
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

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

    def test_api_failure_previews_fresh_public_pages_without_reading_batch(self):
        home = BeautifulSoup(
            '<a data-product-card="11" href="/product/11">'
            '<div class="price-info"><div class="discounted-price">۱٬۰۰۰٬۰۰۰</div>'
            '<div class="price">۶۰۰٬۰۰۰</div>تومان</div></a>', "html.parser"
        )
        product = BeautifulSoup(
            '<script id="pdp-data" type="application/json">'
            + json.dumps({"product": self.row}) + '</script>', "html.parser"
        )
        with (
            patch("sys.argv", ["telegram_digest.py"]),
            patch.object(digest, "deals", side_effect=digest.PublicDataError("Unexpected content type.")),
            patch.object(digest, "fetch", side_effect=[(home, "now"), (product, "now")]) as fetch,
            patch.object(digest, "read_batch", side_effect=ValueError("Daily offer evidence expired.")) as batch,
            patch.object(digest, "download_photo", return_value=b"jpeg") as download,
            patch.object(digest, "upload_photos") as upload,
            patch("builtins.print") as output,
        ):
            digest.main()
        self.assertEqual(fetch.call_args_list[0].args, ("https://shopino.app/", "text/html"))
        self.assertEqual(fetch.call_args_list[1].args, (self.card["url"], "text/html"))
        download.assert_called_once_with(self.row["medias"][0]["url"])
        output.assert_any_call("Preview verified 1 offer(s) including JPEGs: 11")
        batch.assert_not_called()
        upload.assert_not_called()
