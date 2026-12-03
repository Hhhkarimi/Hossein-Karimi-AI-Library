"""Read-only Shopino MCP server. Python 3.10+, beautifulsoup4 and jsonschema."""
import json
import sqlite3
import re
import sys
from threading import Lock
import time
import unicodedata
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener
from urllib.parse import parse_qsl, quote, urlencode, urljoin, urlsplit

from bs4 import BeautifulSoup
from jsonschema import Draft202012Validator
from discounts import advertised, observe, positive_price

BASE = "https://shopino.app/"
PROTOCOL = "2024-11-05"
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩يك٬", "01234567890123456789یک,")
PRODUCT_PATH = re.compile(r"/product/([0-9]{1,12})/?$")
MONEY = re.compile(r"(?<![\d,])([0-9]+(?:,[0-9]{3})*)\s*تومان(?!ی)")
CACHE = OrderedDict()
CACHE_LOCK = Lock()


class PublicDataError(Exception):
    pass


class SameSiteRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urlsplit(newurl)[:2] != urlsplit(req.full_url)[:2]:
            raise PublicDataError("Unexpected redirect from Shopino.")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).translate(DIGITS)
                    .replace("\u200c", " ").casefold().split())


def fetch(url, accept):
    path = (url, accept)
    with CACHE_LOCK:
        entry = CACHE.get(path)
        if entry and time.monotonic() - entry[0] < 60:
            return entry[1:]
    req = Request(url, headers={"User-Agent": "ShopinoReader/1.0", "Accept": accept})
    try:
        with build_opener(SameSiteRedirect()).open(req, timeout=7) as response:
            if response.headers.get_content_type() != accept:
                raise PublicDataError("Shopino returned an unexpected content type.")
            raw = response.read(4_000_001)
    except HTTPError as exc:
        raise PublicDataError(f"Shopino HTTP {exc.code}.") from exc
    except (OSError, URLError) as exc:
        raise PublicDataError("Shopino connection failed or timed out.") from exc
    if len(raw) > 4_000_000:
        raise PublicDataError("Shopino page exceeded the response limit.")
    timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if accept == "text/html":
        doc = BeautifulSoup(raw, "html.parser", from_encoding="utf-8")
    else:
        try:
            doc = json.loads(raw)
        except (ValueError, UnicodeError) as exc:
            raise PublicDataError("Invalid Shopino JSON response.") from exc
        expected = list if url == SALES_URL else dict
        if not isinstance(doc, expected):
            raise PublicDataError("Unexpected Shopino response format.")
    with CACHE_LOCK:
        CACHE[path] = time.monotonic(), doc, timestamp
        CACHE.move_to_end(path)
        if len(CACHE) > 12:
            CACHE.popitem(last=False)
    return doc, timestamp


def price(text):
    match = MONEY.search(normalize(text))
    return int(match[1].replace(",", "")) if match else None


def home_cards(doc):
    items = {}
    for anchor in doc.select("a[href]"):
        url = urlsplit(urljoin(BASE, anchor["href"]))
        match = PRODUCT_PATH.fullmatch(url.path)
        if not match or url.netloc != "shopino.app" or url.scheme != "https":
            continue
        label = anchor.get_text(" ", strip=True)
        if not label:
            continue
        pid = match[1]
        card = dict(id=pid, label=label[:500], price_toman=price(label), url=BASE+"product/"+pid)
        if pid not in items or items[pid]["price_toman"] is None:
            items[pid] = card
    if not items:
        raise PublicDataError("No readable product cards on the Shopino home page.")
    return list(items.values())


def featured(query="", max_price_toman=None, limit=12, offset=0, sort="page", source="live"):
    if source == "snapshot":
        saved = json.loads(Path(__file__).with_name("snapshot.json").read_text("utf-8"))
        rows, stamp = saved["items"], saved["retrieved_on"]
    else:
        doc, stamp = fetch(BASE, "text/html")
        rows = home_cards(doc)
    words = normalize(query).split()
    rows = [r for r in rows if all(w in normalize(r["label"]) for w in words)
            and (max_price_toman is None or
                 (r["price_toman"] is not None and r["price_toman"] <= max_price_toman))]
    if sort == "cheapest":
        rows.sort(key=lambda r: (r["price_toman"] is None, r["price_toman"] or 0))
    end = offset + limit
    return dict(source=source, source_url=BASE, retrieved_at=stamp, scope="homepage_cards",
                matched=len(rows), items=rows[offset:end], next_offset=end if end < len(rows) else None)


API = "https://api-go.shopino.app/api/v1/app/products/"
SALES_URL = "https://api-go.shopino.app/api/v1/app/product-sliders/"
PAGING = {"cursor", "search_seed", "c", "fid", "videos_after", "page", "offset"}


def card(row):
    if not isinstance(row, dict) or not re.fullmatch(r"[0-9]{1,12}", str(row.get("id", ""))):
        raise PublicDataError("Missing or invalid Shopino product ID.")
    pid = str(row["id"])
    shop = row.get("shop") or {}
    return dict(id=pid, title=row.get("title"), shop=shop.get("title"),
                in_stock=row.get("in_stock"), price_toman=payable(row), url=BASE+"product/"+pid)


def payable(row):
    for key in ("discounted_price", "price"):
        value = row.get(key)
        if positive_price(value):
            return value
    return None


def deals(min_percent=30, min_saving_toman=0, max_price_toman=None,
          flash_only=False, sort="percent", limit=20):
    sections, stamp = fetch(SALES_URL, "application/json")
    now = datetime.now(timezone.utc)
    offers = {}
    for section in sections:
        flash = bool(section.get("flash_sale"))
        if flash_only and not flash:
            continue
        end = section.get("ends_at")
        if end:
            try:
                expires = datetime.fromisoformat(str(end).replace("Z", "+00:00"))
                if expires.tzinfo is None or expires <= now:
                    continue
            except ValueError:
                continue
        for row in section.get("products") or []:
            sale = advertised(row)
            if not sale or row.get("in_stock") is not True:
                continue
            if sale["saving_toman"]*100 < min_percent*sale["reference_toman"]:
                continue
            if sale["saving_toman"] < min_saving_toman or (
                    max_price_toman is not None and sale["offer_toman"] > max_price_toman):
                continue
            item = card(row)
            if item["id"] in offers and not flash:
                continue
            offers[item["id"]] = dict(**item, advertised_discount=sale, flash_sale=flash,
                                      ends_at=end, section=section.get("title_simple"))
    key = "saving_toman" if sort == "saving" else "percent"
    ranked = sorted(offers.values(), key=lambda item: -item["advertised_discount"][key])
    return dict(items=ranked[:limit], matched=len(ranked), source_url=SALES_URL,
                retrieved_at=stamp, evidence="seller_displayed_prices")


def verify_discount(product_id, variant_id=None, min_percent=30):
    row, stamp = fetch(API+product_id+"/", "application/json")
    item = card(row)
    if item["id"] != product_id:
        raise PublicDataError("Unexpected product ID in response.")
    variants = row.get("variations") or []
    if variants and not variant_id:
        raise PublicDataError("Select a variant_id from the product tool to track an exact offer.")
    offer = row
    if variant_id:
        offer = next((v for v in variants if str(v.get("id")) == variant_id), None)
        if not offer:
            raise PublicDataError("Variant not found for this product.")
    current = payable(offer)
    seller = (row.get("shop") or {}).get("id")
    quantity = offer.get("stock_quantity")
    available = positive_price(quantity) if variant_id else row.get("in_stock") is True
    if current is None or not available or seller is None:
        raise PublicDataError("A priced, in-stock offer and an identifiable seller are required.")
    key = json.dumps([str(seller), product_id, variant_id])
    try:
        history = observe(key, current, stamp[:10], min_percent)
    except (OSError, sqlite3.Error) as exc:
        raise PublicDataError("Cannot write the price history. Set SHOPINO_HISTORY_DB to a writable file.") from exc
    return dict(product_id=product_id, variant_id=variant_id, seller_id=seller, price_toman=current,
                advertised_discount=advertised(offer), history=history, url=item["url"], retrieved_at=stamp)


def search(query, max_price_toman=None, in_stock=True, sort="relevance", limit=20, cursor=""):
    query = normalize(query)
    if len(query) < 2 or query in (".", ".."):
        raise PublicDataError("Enter at least two characters of a product name.")
    params = dict(parse_qsl(cursor))
    if params.keys() - PAGING:
        raise PublicDataError("Invalid pagination cursor.")
    params["page_size"] = limit
    if in_stock:
        params["in_stock"] = "true"
    if sort != "relevance":
        params["sort"] = {"cheapest": "price", "newest": "-datetime"}[sort]
    if max_price_toman is not None:
        params["price_to"] = max_price_toman
    url = API+"search/"+quote(query, safe="")+"/?"+urlencode(params)
    page, stamp = fetch(url, "application/json")
    if not isinstance(page.get("results"), list):
        raise PublicDataError("Shopino search response did not contain results.")
    items = [card(row) for row in page["results"][:limit]]
    if max_price_toman is not None:
        items = [r for r in items if r["price_toman"] is not None and r["price_toman"] <= max_price_toman]
    next_query = urlsplit(page.get("next") or "").query
    next_cursor = urlencode([(k,v) for k,v in parse_qsl(next_query) if k in PAGING])
    return dict(items=items, next_cursor=next_cursor or None, retrieved_at=stamp, source_url=url)


def product(product_id):
    row, stamp = fetch(API+product_id+"/", "application/json")
    result = card(row)
    if result["id"] != product_id:
        raise PublicDataError("Unexpected product ID in response.")
    variants = row.get("variations") or []
    result.update(retrieved_at=stamp, variant_count=len(variants), variants=[
        dict(id=v.get("id"), price_toman=payable(v), stock=v.get("stock_quantity"),
             options={a.get("name"): a.get("option") for a in v.get("attributes") or []})
        for v in variants[:100]])
    return result


def compare(product_ids):
    def read(pid):
        try:
            return product(pid)
        except PublicDataError as exc:
            return {"id": pid, "error": str(exc)}
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows = list(pool.map(read, product_ids))
    priced = [r for r in rows if r.get("price_toman") is not None]
    minimum = min((r["price_toman"] for r in priced), default=None)
    return dict(items=rows, priced_count=len(priced), lowest_displayed_toman=minimum,
                lowest_ids=[r["id"] for r in priced if r["price_toman"] == minimum])


ID = {"type": "string", "pattern": "^[0-9]{1,12}$"}
def integer(low, high):
    return {"type": "integer", "minimum": low, "maximum": high}


def tool(fn, description, properties, required=()):
    return {"name": fn.__name__, "description": description,
            "annotations": {"readOnlyHint": True, "destructiveHint": False, "openWorldHint": True},
            "inputSchema": {"type": "object", "properties": properties,
                            "required": list(required), "additionalProperties": False}}


TOOLS = [
    tool(deals, "پیشنهادهای موجود شاپینو براساس درصد و مبلغ تخفیف اعلامی؛ شامل فیلتر فروش ویژه و زمان پایان اعلام‌شده.",
         {"min_percent": integer(1, 99), "min_saving_toman": integer(0, 10**12),
          "max_price_toman": integer(0, 10**12), "flash_only": {"type": "boolean"},
          "sort": {"enum": ["percent", "saving"]}, "limit": integer(1, 100)}),
    tool(verify_discount, "ثبت محلی قیمت همین فروشنده و تنوع، و بررسی افت نسبت به سابقهٔ ۳۰ روزه. حداقل سه روز مشاهدهٔ قبلی لازم است.",
         {"product_id": ID, "variant_id": ID, "min_percent": integer(1, 99)}, ["product_id"]),
    tool(search, "جست‌وجو در کاتالوگ شاپینو با عبارت فارسی، سقف قیمت به تومان، موجودی و صفحه‌بندی.",
         {"query": {"type": "string", "minLength": 2, "maxLength": 100},
          "max_price_toman": integer(0, 10**12), "in_stock": {"type": "boolean"},
          "sort": {"enum": ["relevance", "cheapest", "newest"]}, "limit": integer(1, 50),
          "cursor": {"type": "string", "maxLength": 1000}}, ["query"]),
    tool(featured, "جست‌وجو در کالاهای صفحهٔ اول شاپینو با سقف قیمت به تومان. منبع پیش‌فرض زنده است. snapshot نمونهٔ تاریخ‌دار و محدود است.",
         {"query": {"type": "string", "maxLength": 120}, "max_price_toman": integer(0, 10**12),
          "sort": {"enum": ["page", "cheapest"]}, "source": {"enum": ["live", "snapshot"]},
          "limit": integer(1, 50), "offset": integer(0, 100000)}),
    tool(product, "عنوان، قیمت، فروشنده و موجودی حداکثر ۱۰۰ تنوع رنگ و سایز محصول با شناسهٔ عددی.",
         {"product_id": ID}, ["product_id"]),
    tool(compare, "مقایسهٔ قیمت نمایشی ۲ تا ۶ محصول شاپینو. هزینهٔ ارسال در مقایسه لحاظ نمی‌شود.",
         {"product_ids": {"type": "array", "items": ID, "minItems": 2, "maxItems": 6, "uniqueItems": True}},
         ["product_ids"])
]
next(t for t in TOOLS if t["name"] == "verify_discount")["annotations"]["readOnlyHint"] = False
HANDLERS = {fn.__name__: fn for fn in (search, featured, product, compare, deals, verify_discount)}
SCHEMAS = {t["name"]: Draft202012Validator(t["inputSchema"]) for t in TOOLS}


def error(request_id, code, message):
    return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}


def handle(msg):
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return error(None, -32600, "Invalid JSON-RPC request")
    if "id" not in msg:
        return None
    rid, method, params = msg["id"], msg["method"], msg.get("params", {})
    if not isinstance(params, dict):
        return error(rid, -32602, "Expected an object for params")
    if method == "initialize":
        result = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                  "serverInfo": {"name": "shopino-reader", "version": "1.1.0"}}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        name, args = params.get("name"), params.get("arguments", {})
        if not isinstance(name, str) or name not in HANDLERS:
            return error(rid, -32602, "Unknown tool")
        problem = next(SCHEMAS[name].iter_errors(args), None)
        if problem:
            return error(rid, -32602, problem.message[:300])
        try:
            data = HANDLERS[name](**args)
            result = {"content": [{"type": "text", "text": json.dumps(data, ensure_ascii=False)}]}
        except PublicDataError as exc:
            result = {"isError": True, "content": [{"type": "text", "text": str(exc)}]}
    else:
        return error(rid, -32601, "Method not found")
    return {"jsonrpc": "2.0", "id": rid, "result": result}


if __name__ == "__main__":
    for line in sys.stdin.buffer:
        try:
            response = handle(json.loads(line))
        except (ValueError, RecursionError):
            response = error(None, -32700, "Invalid JSON")
        except Exception:
            response = error(None, -32603, "Internal server error")
        if response is not None:
            print(json.dumps(response, ensure_ascii=True), flush=True)
