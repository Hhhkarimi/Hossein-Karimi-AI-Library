import json
import unittest
from unittest.mock import patch
from bs4 import BeautifulSoup
import server


class ReaderTests(unittest.TestCase):
    def test_featured_filter(self):
        data = server.featured(query="كيف", max_price_toman=500000, source="snapshot")
        self.assertEqual([r["id"] for r in data["items"]], ["2466174"])

    def test_persian_prices_and_external_links(self):
        doc = BeautifulSoup('<a href="/product/12">نام ۱٬۲۵۰٬۰۰۰ تومان</a>'
                            '<a href="https://example.org/product/13">other</a>', "html.parser")
        cards = server.home_cards(doc)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]["price_toman"], 1250000)

    def test_search_cursor_and_missing_price(self):
        page = {"results": [{"id": 21, "price": 0}], "next": "/?sort=price&cursor=x"}
        with patch.object(server, "fetch", return_value=(page, "now")):
            data = server.search("کفش")
        self.assertEqual(data["next_cursor"], "cursor=x")
        self.assertIsNone(data["items"][0]["price_toman"])

    def test_partial_compare(self):
        def fetch(url, accept):
            if url.endswith("/21/"):
                return {"id": 21, "discounted_price": 150, "price": 350}, "now"
            raise server.PublicDataError("Timeout")
        with patch.object(server, "fetch", fetch):
            result = server.compare(["21", "34"])
        self.assertEqual(result["lowest_ids"], ["21"])
        self.assertIn("error", result["items"][1])

    def test_invalid_args(self):
        message = {"jsonrpc":"2.0", "id":1, "method":"tools/call",
                   "params":{"name":"product", "arguments":{"product_id":"../"}}}
        self.assertEqual(server.handle(message)["error"]["code"], -32602)
