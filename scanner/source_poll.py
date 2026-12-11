from __future__ import annotations
import os
from datetime import datetime, timezone
import pandas as pd
from scanner.db import get_source_last_poll, set_source_last_poll, upsert_listings
from scanner.sources.http_json import fetch_authorized_listings

SOURCE_ID = "configured_json_api"

def poll_authorized_source():
    """Poll a configured API no more often than the configured interval."""
    if not os.getenv("LISTING_API_URL", "").strip():
        return {"status": "not_configured"}
    try:
        interval = max(30, int(os.getenv("LISTING_API_POLL_SECONDS", "300")))
    except ValueError:
        interval = 300

    now = datetime.now(timezone.utc)
    last = get_source_last_poll(SOURCE_ID)
    if last:
        try:
            elapsed = (now - datetime.fromisoformat(last)).total_seconds()
            if elapsed < interval:
                return {"status": "waiting", "seconds_until_next_poll": int(interval - elapsed)}
        except ValueError:
            pass

    try:
        frame = fetch_authorized_listings()
        count = upsert_listings(frame) if frame is not None and not frame.empty else 0
        set_source_last_poll(SOURCE_ID, now.isoformat())
        return {"status": "polled", "rows": count}
    except Exception as exc:
        # Record failed attempts too, to avoid repeatedly hitting a failing provider.
        set_source_last_poll(SOURCE_ID, now.isoformat())
        return {"status": "error", "message": str(exc)}
