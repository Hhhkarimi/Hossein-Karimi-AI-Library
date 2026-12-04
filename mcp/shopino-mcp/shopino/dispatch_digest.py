"""Verify Shopino offers locally and start the GitHub Actions digest."""
import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from digest_bundle import TEHRAN, dispatch_inputs
from telegram_digest import load_offers, prepare_photos


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--publish", action="store_true")
    parser.add_argument("--state-dir", type=Path)
    args = parser.parse_args()
    if args.publish and args.state_dir is None:
        parser.error("--publish requires --state-dir.")

    checked_at = datetime.now(TEHRAN)
    marker = None
    if args.publish:
        args.state_dir.mkdir(parents=True, exist_ok=True)
        marker = args.state_dir / f"{checked_at.date().isoformat()}.txt"
        if marker.exists():
            print(f"This date has already been dispatched or attempted: {marker}")
            return

    offers, photos = prepare_photos(load_offers(allow_saved_batch=False))
    if not offers and args.publish:
        print("No matching offers.")
        return
    inputs = dispatch_inputs(offers, photos, checked_at, args.publish)
    command = ["gh", "workflow", "run", "shopino-telegram.yml", "--ref", "main", "--json"]
    if marker:
        try:
            with marker.open("x", encoding="utf-8") as receipt:
                receipt.write("Dispatch attempted. Check Actions before retrying.\n")
        except FileExistsError:
            print(f"This date has already been dispatched or attempted: {marker}")
            return
    result = subprocess.run(command, input=json.dumps(inputs), text=True, capture_output=True, check=False)
    if result.returncode:
        raise RuntimeError(f"GitHub Actions dispatch failed. Check Actions before retrying. {result.stderr.strip()}")
    if marker:
        marker.write_text(result.stdout, encoding="utf-8")
    print(result.stdout.strip())


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError) as exc:
        sys.exit(str(exc))
