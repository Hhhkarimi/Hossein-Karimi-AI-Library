"""Discount arithmetic and local, per-offer price observations."""
import math
import os
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path
from statistics import median


def positive_price(value):
    return type(value) in (int, float) and math.isfinite(value) and value > 0


def advertised(row):
    before, after = row.get("price"), row.get("discounted_price")
    if not (positive_price(before) and positive_price(after) and before > after):
        return None
    return {"reference_toman": before, "offer_toman": after, "saving_toman": before-after,
            "percent": round((before-after)*100/before, 2)}


def observe(key, price, day, threshold):
    configured = os.environ.get("SHOPINO_HISTORY_DB")
    path = Path(configured) if configured else Path.home()/".shopino-mcp"/"prices.sqlite3"
    path.parent.mkdir(parents=True, exist_ok=True)
    start = (date.fromisoformat(day) - timedelta(days=30)).isoformat()
    with closing(sqlite3.connect(path, timeout=5)) as db, db:
        db.execute("""CREATE TABLE IF NOT EXISTS prices
                   (offer TEXT, day TEXT, low NUMERIC NOT NULL, PRIMARY KEY (offer, day))""")
        db.execute("""INSERT INTO prices VALUES (?, ?, ?) ON CONFLICT(offer, day)
                   DO UPDATE SET low=min(low, excluded.low)""", (key, day, price))
        history = db.execute("SELECT low FROM prices WHERE offer=? AND day>=? AND day<?",
                             (key, start, day)).fetchall()
    baseline = median(x[0] for x in history) if len(history) >= 3 else None
    drop = (baseline-price)*100/baseline if baseline else None
    return {"status": "insufficient_history" if drop is None else
            ("observed_drop" if drop >= threshold else "below_threshold"),
            "prior_days": len(history), "window_days": 30, "median_daily_low_toman": baseline,
            "drop_percent": round(drop, 2) if drop is not None else None, "threshold_percent": threshold}
