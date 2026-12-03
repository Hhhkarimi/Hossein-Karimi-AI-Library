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

from server import API, PublicDataError, advertised, deals, fetch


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


def shortlist():
    feed = deals(min_percent=30, limit=30)
    selected = []
    for card in feed["items"]:
        row, _ = fetch(API + card["id"] + "/", "application/json")
        promo = advertised(row)
        if str(row.get("id")) != card["id"] or row.get("in_stock") is not True or not promo:
            continue
        if promo["saving_toman"] * 100 < 30 * promo["reference_toman"]:
            continue
        # A stale slider can still carry yesterday's price or an expired promotion.
        if promo != card["advertised_discount"]:
            continue
        photo = product_photo(row)
        if photo and row.get("title"):
            selected.append(dict(card, photo=photo, title=row["title"]))
        if len(selected) == 5:
            break
    return selected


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
    if not product_photo({"medias": [{"url": url}]}):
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


def publish(method, payload, token):
    fields = dict(payload)
    files = {}
    if method == "sendPhoto":
        files["photo"] = ("product.jpg", download_photo(fields.pop("photo")), "image/jpeg")
    elif method == "sendMediaGroup":
        media = [dict(item) for item in fields["media"]]
        for index, item in enumerate(media):
            key = f"photo{index}"
            files[key] = (key + ".jpg", download_photo(item["media"]), "image/jpeg")
            item["media"] = "attach://" + key
        fields["media"] = json.dumps(media, ensure_ascii=False)
    else:
        raise ValueError("Unsupported Telegram photo method.")
    return upload_photos(method, fields, files, token)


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


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    token = os.environ.get("SHOPINO_TELEGRAM_BOT_TOKEN", "").strip()
    channel = os.environ.get("SHOPINO_TELEGRAM_CHAT_ID", "").strip()
    if args.publish and not (token and channel):
        raise RuntimeError("Configure SHOPINO_TELEGRAM_BOT_TOKEN and SHOPINO_TELEGRAM_CHAT_ID.")
    items = shortlist()
    if not items:
        print("No matching in-stock offers with current prices and product photos.")
        return
    day = datetime.now(ZoneInfo("Asia/Tehran")).date().isoformat()
    method, payload = telegram_post(items, day, channel)
    if args.publish:
        publish(method, payload, token)
        print(f"Telegram confirmed delivery for {len(items)} offers.")
    else:
        payload["chat_id"] = "(preview)"
        print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (PublicDataError, RuntimeError) as exc:
        sys.exit(str(exc))
