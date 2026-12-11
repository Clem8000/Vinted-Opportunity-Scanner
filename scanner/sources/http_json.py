from __future__ import annotations
import os
from urllib.parse import urlparse
import pandas as pd
import requests

def fetch_authorized_listings():
    """Fetch normalized listing records from a user-configured, authorized JSON API."""
    url = os.getenv("LISTING_API_URL", "").strip()
    if not url:
        return None
    parsed = urlparse(url)
    if parsed.scheme != "https" and parsed.hostname not in {"localhost", "127.0.0.1"}:
        raise ValueError("The listing API must use HTTPS (except localhost for development).")

    headers = {"Accept": "application/json"}
    token = os.getenv("LISTING_API_TOKEN", "").strip()
    if token:
        headers["Authorization"] = "Bearer " + token

    response = requests.get(url, headers=headers, timeout=20)
    response.raise_for_status()
    payload = response.json()
    items_key = os.getenv("LISTING_API_ITEMS_KEY", "items").strip()
    if isinstance(payload, list):
        items = payload
    else:
        items = payload
        for part in filter(None, items_key.split(".")):
            if not isinstance(items, dict) or part not in items:
                raise ValueError("The configured items key was not found in the API response.")
            items = items[part]
    if not isinstance(items, list):
        raise ValueError("The API response must contain a list of listing objects.")
    frame = pd.DataFrame(items)
    if not frame.empty and not {"title", "price"}.issubset(frame.columns):
        raise ValueError("API records must include at least title and price fields.")
    return frame
