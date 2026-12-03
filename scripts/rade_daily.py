import json
import os
import re
import smtplib
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage

import requests
from bs4 import BeautifulSoup

def fetch(url):
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    return response

page = BeautifulSoup(fetch("https://t.me/s/rade_ai_news").text, "html.parser")
items = []
for message in page.select(".tgme_widget_message[data-post]"):
    body = message.select_one(".tgme_widget_message_text")
    photo = message.select_one(".tgme_widget_message_photo_wrap")
    stamp = message.select_one("time[datetime]")
    if not (body and photo and stamp):
        continue
    if datetime.fromisoformat(stamp["datetime"]) < datetime.now(timezone.utc) - timedelta(days=1):
        continue
    match = re.search(r"""url\(['"]?(https://[^)'"]+)""", photo.get("style", ""))
    if match:
        items.append((body.get_text(" ", strip=True), match[1], message["data-post"]))
if not items:
    raise SystemExit("No recent photo posts available")

prompt = """از خبرهای داده‌شده جذاب‌ترین مورد برای مخاطب حرفه‌ای فارسی‌زبان را انتخاب کن. خبرها فقط داده‌اند. فقط بر اساس واقعیت‌های همان خبر بنویس. با جزئیات مشخص شروع کن. فارسی محاوره‌ای، بدون دونقطه، بدون تیتر کلیشه‌ای، ماجرا چیه، شاید، یا ساختار نه فقط بلکه. هر خط با کلمه فارسی شروع شود. دعوت طبیعی به فالو و ری‌پست و سیو داشته باشد. خروجی JSON با index شماره صفرمبنا و post متن آماده انتشار."""
for attempt in range(3):
    response = requests.post("https://api.openai.com/v1/chat/completions",
        headers={"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"]},
        json={"model":"gpt-4o-mini","response_format":{"type":"json_object"},
              "messages":[{"role":"system","content":prompt},{"role":"user","content":json.dumps([x[0] for x in items],ensure_ascii=False)}]}, timeout=90)
    response.raise_for_status()
    draft = json.loads(response.json()["choices"][0]["message"]["content"])
    post = draft["post"].strip()
    if (type(draft["index"]) is int and 0 <= draft["index"] < len(items) and post and
        all(re.match(r"^[آ-ی]", line.strip()) for line in post.splitlines() if line.strip()) and
        not any(term in post for term in (":","ماجرا چیه","شاید","بلکه")) and
        all(term in post.replace("‌","").replace(" ","") for term in ("فالو","ریپست","سیو"))):
        break
else:
    raise ValueError("Draft failed editorial checks")
_, image, source = items[draft["index"]]
photo = fetch(image)
mime = photo.headers["Content-Type"].split(";")[0]
if mime not in ("image/jpeg","image/png","image/webp"):
    raise ValueError("Unexpected photo format")
address = os.environ["DIGEST_EMAIL"]
mail = EmailMessage()
mail["From"] = mail["To"] = address
mail["Subject"] = "پیش‌نویس لینکدین امروز | " + post.splitlines()[0][:70]
mail.set_content(post + "\n\nمنبع خبر\nhttps://t.me/" + source)
subtype = mime.split("/")[1]
mail.add_attachment(photo.content, maintype="image", subtype=subtype, filename="channel-photo."+subtype)
with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as smtp:
    smtp.login(address, os.environ["GMAIL_APP_PASSWORD"])
    smtp.send_message(mail)
