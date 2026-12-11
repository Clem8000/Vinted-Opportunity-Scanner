from __future__ import annotations
import hashlib
from pathlib import Path
import pandas as pd
from scanner.db import is_file_processed, mark_file_processed, upsert_listings

INBOX_DIR = Path("data/inbox")

def scan_inbox():
    """Import new CSV files placed in data/inbox; identical file contents are only processed once."""
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    results = []
    for path in sorted(INBOX_DIR.glob("*.csv")):
        try:
            payload = path.read_bytes()
            fingerprint = hashlib.sha256(payload).hexdigest()
            if is_file_processed(fingerprint):
                continue
            frame = pd.read_csv(path)
            if "title" not in frame.columns or "price" not in frame.columns:
                results.append({"file": path.name, "status": "ignored: required columns title and price are missing"})
                continue
            count = upsert_listings(frame)
            mark_file_processed(fingerprint, path.name, count)
            results.append({"file": path.name, "status": "imported", "rows": count})
        except Exception as exc:
            results.append({"file": path.name, "status": f"error: {exc}"})
    return results
