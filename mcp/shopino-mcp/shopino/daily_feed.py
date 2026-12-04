"""Validate the independently collected daily Shopino offer batch."""
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from zoneinfo import ZoneInfo

from discounts import advertised

# Published product imagery on Shopino, seller and manufacturer CDNs.
PHOTO_HOSTS = ("shopino.app", "dkstatics-public.digikala.com", "img.ltwebstatic.com",
               "janebi.com", "janebistar.com", "lunato.shop", "media-amazon.com", "images.asos-media.com",
               "static.nike.com", "assets.adidas.com", "casio.com", "sheglam.com")
FEED = Path(__file__).resolve().parents[1] / "daily" / "offers.json"


def trusted_photo(url):
    p = urlsplit(url)
    host = p.hostname or ""
    return (p.scheme == "https" and not p.username and not p.password and p.port in (None, 443)
            and any(host == h or host.endswith("." + h) for h in PHOTO_HOSTS))


def read_batch(path=FEED, now=None):
    return validate_batch(json.loads(path.read_text(encoding="utf-8")), now)


def validate_batch(data, now=None):
    now = now or datetime.now(timezone.utc)
    stamp = datetime.fromisoformat(data["checked_at"].replace("Z", "+00:00"))
    tehran = ZoneInfo("Asia/Tehran")
    if (stamp.tzinfo is None or stamp.astimezone(tehran).date() != now.astimezone(tehran).date()
            or not timedelta(0) <= now - stamp <= timedelta(hours=2)):
        raise ValueError("Daily offer evidence expired or has an invalid timestamp.")
    rows = data["items"]
    if not isinstance(rows, list) or len(rows) > 5:
        raise ValueError("Expected up to five offers.")
    items, seen = [], set()
    for row in rows:
        pid = row["product_id"]
        url = "https://shopino.app/product/" + pid
        prices = (row["reference_toman"], row["offer_toman"])
        if (not re.fullmatch(r"[0-9]{1,12}", pid) or pid in seen or row["product_url"] != url
                or not all(type(p) is int and 0 < p <= 10**12 for p in prices)
                or not all(isinstance(row[k], str) and row[k].strip() for k in ("title", "shop"))
                or type(row["flash_sale"]) is not bool or not trusted_photo(row["photo_url"])
                or urlsplit(row["photo_source_url"]).scheme != "https"):
            raise ValueError("Invalid daily offer identity, source or prices.")
        sale = advertised({"price":prices[0], "discounted_price":prices[1]})
        if not sale or sale["saving_toman"] * 100 < prices[0] * 30:
            raise ValueError("Offer is below the discount threshold.")
        seen.add(pid)
        items.append(dict(id=pid, title=row["title"], shop=row["shop"], url=url,
                          flash_sale=row["flash_sale"], photo=row["photo_url"], advertised_discount=sale))
    return items
