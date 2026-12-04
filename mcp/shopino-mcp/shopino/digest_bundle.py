"""Transfer a freshly verified offer batch and its JPEGs to GitHub Actions."""
import base64
import io
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image

from daily_feed import validate_batch

TEHRAN = ZoneInfo("Asia/Tehran")
INPUT_LIMIT = 60_000
IMAGE_SIZES = (480, 384, 320, 256, 200)


def encode_photo(photo, size):
    with Image.open(io.BytesIO(photo)) as img:
        img.thumbnail((size, size))
        out = io.BytesIO()
        img.save(out, "JPEG", quality=72, optimize=True)
    return base64.b64encode(out.getvalue()).decode("ascii")


def unpack_bundle(bundle, now):
    items = validate_batch(bundle, now)
    encoded = bundle["jpegs"]
    if not isinstance(encoded, list) or len(encoded) != len(items):
        raise ValueError("Each offer must have exactly one JPEG.")
    photos = []
    for entry in encoded:
        if not isinstance(entry, str) or len(entry) > INPUT_LIMIT:
            raise ValueError("Invalid JPEG data.")
        raw = base64.b64decode(entry, validate=True)
        with Image.open(io.BytesIO(raw)) as img:
            if img.format != "JPEG" or max(img.size) > IMAGE_SIZES[0]:
                raise ValueError("Unexpected product image format or dimensions.")
            img.load()
        photos.append(raw)
    return items, photos


def dispatch_inputs(items, photos, checked_at, publish):
    rows = []
    for item in items:
        sale = item["advertised_discount"]
        rows.append(dict(product_id=item["id"], title=item["title"], shop=item["shop"], product_url=item["url"],
                         reference_toman=sale["reference_toman"], offer_toman=sale["offer_toman"],
                         photo_url=item["photo"], photo_source_url=item["url"], flash_sale=item["flash_sale"]))
    bundle = dict(checked_at=checked_at.isoformat(), items=rows)
    day = checked_at.astimezone(TEHRAN).date().isoformat()
    for size in IMAGE_SIZES:
        bundle["jpegs"] = [encode_photo(photo, size) for photo in photos]
        # gh workflow run --json decodes inputs as a map of strings.
        inputs = dict(day=day, publish="true" if publish else "false",
                      bundle=json.dumps(bundle, ensure_ascii=False))
        if len(json.dumps(inputs, ensure_ascii=False).encode("utf-8")) <= INPUT_LIMIT:
            unpack_bundle(bundle, datetime.now(TEHRAN))
            return inputs
    raise RuntimeError("The verified JPEGs exceeded the GitHub Actions input limit.")


def read_workflow_bundle(path):
    now = datetime.now(TEHRAN)
    try:
        inputs = json.loads(Path(path).read_text(encoding="utf-8"))["inputs"]
        if inputs["day"] != now.date().isoformat():
            raise ValueError("The dispatch date differs from today's date in Tehran.")
        if len(inputs["bundle"].encode("utf-8")) > INPUT_LIMIT:
            raise ValueError("The Shopino bundle exceeds the input limit.")
        return unpack_bundle(json.loads(inputs["bundle"]), now)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise RuntimeError(f"Unusable prepared Shopino evidence: {exc}") from None
