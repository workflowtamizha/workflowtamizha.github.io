#!/usr/bin/env python3
import csv
import io
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone

CSV_URL = os.environ.get("PUBLIC_FEED_CSV_URL", "").strip()
OUT_PATH = os.environ.get("OUT_PATH", "data/public_feed.json")


def fetch_csv(url: str) -> str:
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "WorkflowTamizha-SyncBot/1.0 (+https://workflowtamizha.github.io)"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8-sig")


def main() -> int:
    if not CSV_URL:
        print("ERROR: PUBLIC_FEED_CSV_URL secret is not set.", file=sys.stderr)
        return 1

    raw = fetch_csv(CSV_URL)
    reader = csv.DictReader(io.StringIO(raw))
    items = []
    for row in reader:
        item_id = (row.get("ID") or "").strip()
        item_type = (row.get("Type") or "").strip().upper()
        if not item_id or item_type not in {"MV", "SV", "KDP"}:
            continue
        items.append({
            "id": item_id,
            "type": item_type,
            "date": (row.get("Date") or "").strip(),
            "title": (row.get("Title") or "").strip(),
            "subtitle": (row.get("Subtitle / Topic") or "").strip(),
            "yt_url": (row.get("YouTube URL") or "").strip(),
            "ig_url": (row.get("Instagram URL") or "").strip(),
            "fb_url": (row.get("Facebook URL") or "").strip(),
            "amazon_url": (row.get("Amazon URL") or "").strip(),
        })

    if not items:
        print("WARNING: Parsed 0 rows from CSV; keeping existing JSON.", file=sys.stderr)
        return 0

    new_data = {
        "counts": {
            "mv": sum(1 for x in items if x["type"] == "MV"),
            "sv": sum(1 for x in items if x["type"] == "SV"),
            "kdp": sum(1 for x in items if x["type"] == "KDP"),
            "total": len(items),
        },
        "items": items,
    }

    if os.path.exists(OUT_PATH):
        try:
            with open(OUT_PATH, "r", encoding="utf-8") as f:
                old_data = json.load(f)
            if old_data.get("items") == items:
                print(f"No changes ({len(items)} items).")
                return 0
        except Exception:
            pass

    output = {
        "updated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        **new_data,
    }
    os.makedirs(os.path.dirname(OUT_PATH) or ".", exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)
    print(f"Updated {OUT_PATH} with {len(items)} items.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
