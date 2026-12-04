"""Publish a single Persian daily digest of current Shopino offers."""
import argparse
import html
import io
import json
import os
import sys
from datetime import datetime
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, build_opener
from zoneinfo import ZoneInfo

import requests
from PIL import Image, ImageOps

from daily_feed import read_batch, trusted_photo
from digest_bundle import read_workflow_bundle
from server import API, BASE, PRODUCT_PATH, PublicDataError, advertised, deals, fetch, price


def product_photo(row):
    for media in row.get("medias") or []:
        if not isinstance(media, dict) or media.get("is_video"):
            continue
        url = media.get("url")
        if isinstance(url, str):
            parts = urlsplit(url)
            host = parts.hostname or ""
            if parts.scheme == "https" and (host == "shopino.app" or host.endswith(".shopino.app")):
                return url
    return None


def confirmed_offer(card, row):
    promo = advertised(row)
    if str(row.get("id")) != card["id"] or row.get("in_stock") is not True or not promo:
        return None
    # The listing and detail must agree on both prices.
    if promo != card["advertised_discount"] or promo["saving_toman"] * 100 < 30 * promo["reference_toman"]:
        return None
    photo = product_photo(row)
    if photo and row.get("title"):
        return dict(card, photo=photo, title=row["title"])
    return None


def shortlist():
    feed = deals(min_percent=30, limit=30)
    selected = []
    for card in feed["items"]:
        row, _ = fetch(API + card["id"] + "/", "application/json")
        item = confirmed_offer(card, row)
        if item:
            selected.append(item)
        if len(selected) == 5:
            break
    return selected


def public_cards(home):
    cards = {}
    priced_cards = False
    for anchor in home.select("a[data-product-card][href]"):
        path = PRODUCT_PATH.fullmatch(anchor["href"])
        current = anchor.select_one(".price-info .price")
        if not path or not current:
            continue
        pid = path[1]
        current_price = price(current.get_text(strip=True) + " تومان")
        if current_price is None:
            continue
        priced_cards = True
        previous = anchor.select_one(".price-info .discounted-price")
        if pid in cards or not previous:
            continue
        promo = advertised({"price": price(previous.get_text(strip=True) + " تومان"),
                            "discounted_price": current_price})
        if promo and promo["saving_toman"] * 100 >= 30 * promo["reference_toman"]:
            cards[pid] = dict(id=pid, url=BASE + "product/" + pid, advertised_discount=promo)
    if not priced_cards:
        raise PublicDataError("No readable product prices on the Shopino home page.")
    return list(cards.values())[:30]


def public_product(url):
    page, _ = fetch(url, "text/html")
    script = page.select_one('script#pdp-data[type="application/json"]')
    try:
        row = json.loads(script.get_text())["product"] if script else None
    except (ValueError, KeyError, TypeError):
        row = None
    if not isinstance(row, dict):
        raise PublicDataError("No readable product details on the Shopino product page.")
    return row


def public_shortlist():
    home, _ = fetch(BASE, "text/html")
    candidates = public_cards(home)
    selected = []
    last_error = None
    for card in candidates:
        try:
            row = public_product(card["url"])
        except PublicDataError as exc:
            last_error = exc
            continue
        shop = row.get("shop")
        seller = shop.get("title") if isinstance(shop, dict) else None
        if not isinstance(seller, str) or not seller.strip():
            continue
        item = confirmed_offer(dict(card, shop=seller, flash_sale=row.get("flash_sale") is True), row)
        if item:
            selected.append(item)
        if len(selected) == 5:
            break
    if not selected and last_error:
        raise last_error
    return selected


def load_offers(allow_saved_batch=True):
    for source, load in (("Shopino API", shortlist), ("live public Shopino pages", public_shortlist)):
        try:
            items = load()
        except PublicDataError as exc:
            print(f"{source} unavailable: {exc}", flush=True)
        else:
            print(f"Offer source: {source}.")
            return items
    if not allow_saved_batch:
        raise RuntimeError("Could not verify fresh Shopino offers.")
    try:
        items = read_batch()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"Unusable daily evidence: {exc}") from None
    print("Offer source: time-checked public Shopino pages.")
    return items


def fa(value):
    return str(value).translate(str.maketrans("0123456789,.", "۰۱۲۳۴۵۶۷۸۹٬٫"))


def money(amount):
    return fa(format(amount, ",.0f"))


def telegram_post(items, day, chat_id):
    media = []
    for i, item in enumerate(items, 1):
        discount = item["advertised_discount"]
        title = html.escape(" ".join(item["title"].split())[:110])
        seller = html.escape(" ".join((item.get("shop") or "").split())[:60])
        label = "فروش ویژه" if item["flash_sale"] else "پیشنهاد تخفیف‌دار"
        caption = (
            f"<b>تخفیف‌های شاپینو | {fa(day)}</b>\n"
            f"{fa(i)} از {fa(len(items))} · {label}\n\n"
            f"<b>{title}</b>\n"
            + (f"فروشگاه {seller}\n" if seller else "")
            + f"قیمت قبل: {money(discount['reference_toman'])} تومان\n"
            f"قیمت پیشنهادی: <b>{money(discount['offer_toman'])} تومان</b>\n"
            f"اختلاف: {money(discount['saving_toman'])} تومان "
            f"({fa(format(discount['percent'], 'g'))}٪)\n\n"
            f'<a href="{html.escape(item["url"], quote=True)}">مشاهدهٔ محصول در شاپینو</a>\n'
            "مبنای تخفیف: قیمت‌های اعلام‌شدهٔ فروشگاه"
        )
        media.append({"type": "photo", "media": item["photo"], "caption": caption, "parse_mode": "HTML"})
    if len(media) == 1:
        pic = media[0]
        return "sendPhoto", dict(chat_id=chat_id, photo=pic["media"], caption=pic["caption"], parse_mode="HTML")
    return "sendMediaGroup", dict(chat_id=chat_id, media=media)


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def download_photo(url):
    if not trusted_photo(url):
        raise RuntimeError("Unexpected product image URL.")
    try:
        with build_opener(NoRedirect()).open(url, timeout=20) as response:
            raw = response.read(8_000_001)
        if len(raw) > 8_000_000:
            raise ValueError("image too large")
        with Image.open(io.BytesIO(raw)) as image:
            if image.width * image.height > 25_000_000:
                raise ValueError("image dimensions exceed limit")
            image.thumbnail((1600, 1600))
            output = io.BytesIO()
            ImageOps.exif_transpose(image).convert("RGB").save(output, "JPEG", quality=90)
            return output.getvalue()
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise RuntimeError(f"Cannot prepare product photo ({type(exc).__name__}).") from None


def upload_photos(method, fields, files, token):
    try:
        response = requests.post(f"https://api.telegram.org/bot{token}/{method}",
                                 data=fields, files=files, timeout=(10, 60), allow_redirects=False)
        reply = response.json()
    except (requests.RequestException, ValueError):
        raise RuntimeError("Telegram delivery unconfirmed. Check the channel before resending.") from None
    if not response.ok or not reply.get("ok"):
        detail = str(reply.get("description", "unconfirmed")).replace(token, "[redacted]")[:180]
        raise RuntimeError(f"Telegram HTTP {response.status_code}: {detail}")
    return reply["result"]


def prepare_photos(items):
    ready, photos = [], []
    for item in items:
        try:
            photo = download_photo(item["photo"])
        except RuntimeError as err:
            print(f"Skipping unavailable photo for product {item['id']}: {err}")
            continue
        ready.append(item)
        photos.append(photo)
    if not ready and items:
        raise RuntimeError("No verified product photo was downloadable.")
    return ready, photos


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--workflow-bundle", action="store_true")
    args = parser.parse_args()
    token = os.environ.get("SHOPINO_TELEGRAM_BOT_TOKEN", "").strip()
    channel = os.environ.get("SHOPINO_TELEGRAM_CHAT_ID", "").strip()
    if args.publish and not (token and channel):
        raise RuntimeError("Configure SHOPINO_TELEGRAM_BOT_TOKEN and SHOPINO_TELEGRAM_CHAT_ID.")
    if args.workflow_bundle:
        ready, photos = read_workflow_bundle(os.environ["GITHUB_EVENT_PATH"])
        print("Offer source: prepared Shopino offers with JPEGs.")
    else:
        ready, photos = prepare_photos(load_offers())
    if not ready:
        print("No matching offers.")
        return
    day = datetime.now(ZoneInfo("Asia/Tehran")).date().isoformat()
    method, payload = telegram_post(ready, day, channel)
    print(f"Preview verified {len(ready)} offer(s) including JPEGs: " + ", ".join(i["id"] for i in ready))
    if args.publish:
        fields = dict(payload)
        files = {}
        if method == "sendPhoto":
            fields.pop("photo")
            files["photo"] = ("product.jpg", photos[0], "image/jpeg")
        else:
            media = [dict(entry) for entry in fields["media"]]
            for i, entry in enumerate(media):
                key = f"photo{i}"
                files[key] = (key + ".jpg", photos[i], "image/jpeg")
                entry["media"] = "attach://" + key
            fields["media"] = json.dumps(media, ensure_ascii=False)
        receipt = upload_photos(method, fields, files, token)
        messages = receipt if isinstance(receipt, list) else [receipt]
        if len(messages) != len(ready):
            raise RuntimeError("Incomplete Telegram receipt; inspect channel before any retry.")
        for msg, item in zip(messages, ready):
            links = {e.get("url") for e in msg.get("caption_entities", [])}
            sale = item["advertised_discount"]
            if (not msg.get("photo") or item["url"] not in links
                    or any(money(sale[k]) not in msg.get("caption", "") for k in
                           ("offer_toman", "reference_toman", "saving_toman"))
                    or msg["chat"].get("username", "").casefold() != channel.lstrip("@").casefold()):
                raise RuntimeError("Unexpected Telegram receipt; inspect channel before any retry.")
            print(f"Receipt https://t.me/{msg['chat']['username']}/{msg['message_id']}")



if __name__ == "__main__":
    try:
        main()
    except (PublicDataError, RuntimeError) as exc:
        sys.exit(str(exc))
