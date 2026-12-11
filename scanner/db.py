import sqlite3
from pathlib import Path
import pandas as pd

DB_PATH = Path("data/opportunities.db")
COLUMNS = ["title", "brand", "category", "price", "url", "created_at", "condition", "shipping_cost", "estimated_resale_price"]

def _connect():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with _connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS listings (
            id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, brand TEXT DEFAULT '',
            category TEXT DEFAULT 'Autre', price REAL NOT NULL DEFAULT 0, url TEXT DEFAULT '',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP, condition TEXT DEFAULT '',
            shipping_cost REAL DEFAULT 0, estimated_resale_price REAL DEFAULT 0,
            unique_key TEXT NOT NULL UNIQUE)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS processed_files (
            fingerprint TEXT PRIMARY KEY, filename TEXT NOT NULL,
            imported_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP, imported_rows INTEGER NOT NULL DEFAULT 0)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS source_state (
            source_id TEXT PRIMARY KEY, last_poll_at TEXT NOT NULL)""")

def is_file_processed(fingerprint):
    with _connect() as conn:
        return conn.execute("SELECT 1 FROM processed_files WHERE fingerprint=?", (fingerprint,)).fetchone() is not None

def mark_file_processed(fingerprint, filename, imported_rows):
    with _connect() as conn:
        conn.execute("INSERT OR IGNORE INTO processed_files (fingerprint, filename, imported_rows) VALUES (?, ?, ?)",
                     (fingerprint, filename, int(imported_rows)))


def get_source_last_poll(source_id):
    with _connect() as conn:
        row = conn.execute("SELECT last_poll_at FROM source_state WHERE source_id=?", (source_id,)).fetchone()
        return row["last_poll_at"] if row else None

def set_source_last_poll(source_id, timestamp):
    with _connect() as conn:
        conn.execute("""INSERT INTO source_state (source_id, last_poll_at) VALUES (?, ?)
            ON CONFLICT(source_id) DO UPDATE SET last_poll_at=excluded.last_poll_at""",
            (source_id, timestamp))

def upsert_listings(frame):
    df = frame.copy()
    for col in COLUMNS:
        if col not in df.columns:
            df[col] = "" if col in {"title","brand","category","url","created_at","condition"} else 0
    df = df[COLUMNS]
    df["title"] = df["title"].fillna("").astype(str).str.strip()
    df = df[df["title"] != ""]
    for col in ["price","shipping_cost","estimated_resale_price"]:
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).clip(lower=0)
    for col in ["brand","category","url","created_at","condition"]:
        df[col] = df[col].fillna("").astype(str)
    df.loc[df["category"].str.strip() == "", "category"] = "Autre"
    df.loc[df["created_at"].str.strip() == "", "created_at"] = pd.Timestamp.utcnow().isoformat()
    rows = []
    for row in df.to_dict(orient="records"):
        row["unique_key"] = row["url"].strip() or "|".join([row["title"].lower(), row["brand"].lower(), str(row["price"]), row["category"].lower()])
        rows.append(row)
    if rows:
        with _connect() as conn:
            conn.executemany("""INSERT INTO listings
            (title,brand,category,price,url,created_at,condition,shipping_cost,estimated_resale_price,unique_key)
            VALUES (:title,:brand,:category,:price,:url,:created_at,:condition,:shipping_cost,:estimated_resale_price,:unique_key)
            ON CONFLICT(unique_key) DO UPDATE SET title=excluded.title,brand=excluded.brand,
            category=excluded.category,price=excluded.price,created_at=excluded.created_at,
            condition=excluded.condition,shipping_cost=excluded.shipping_cost,
            estimated_resale_price=excluded.estimated_resale_price""", rows)
    return len(rows)

def load_listings():
    with _connect() as conn:
        return pd.read_sql_query("SELECT * FROM listings ORDER BY created_at DESC", conn)
