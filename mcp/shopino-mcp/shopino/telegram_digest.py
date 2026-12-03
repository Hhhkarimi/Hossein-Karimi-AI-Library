"""Publish a single Persian daily digest of current Shopino offers."""
import argparse
import html
import json
import os
import sys
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from zoneinfo import ZoneInfo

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


def publish(method, payload, token):
    body = json.dumps(payload).encode()
    request = Request(f"https://api.telegram.org/bot{token}/{method}", data=body,
                      headers={"Content-Type": "application/json"})
    try:
        with build_opener(NoRedirect()).open(request, timeout=60) as response:
            reply = json.load(response)
    except HTTPError as exc:
        raise RuntimeError(f"Telegram HTTP {exc.code}. Check bot, channel access and photo URLs.") from None
    except (OSError, URLError, ValueError):
        raise RuntimeError("Telegram delivery unconfirmed. Check the channel before resending.") from None
    if not reply.get("ok"):
        raise RuntimeError("Telegram did not confirm delivery.")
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
