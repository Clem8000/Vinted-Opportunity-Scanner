import pandas as pd

def score_listings(listings, selling_fees_pct=0.0, extra_cost=0.0):
    df = listings.copy()
    defaults = {"title": "", "brand": "", "category": "Autre", "condition": "", "url": "", "created_at": "", "shipping_cost": 0.0, "estimated_resale_price": 0.0}
    for col, default in defaults.items():
        if col not in df.columns:
            df[col] = default
    for col in ["price", "shipping_cost", "estimated_resale_price"]:
        if col not in df.columns:
            df[col] = 0.0
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0).clip(lower=0)
    fee_rate = max(0.0, min(float(selling_fees_pct), 100.0)) / 100.0
    df["estimated_fees"] = df["estimated_resale_price"] * fee_rate
    df["total_cost"] = df["price"] + df["shipping_cost"] + max(0.0, float(extra_cost))
    df["net_profit"] = df["estimated_resale_price"] - df["estimated_fees"] - df["total_cost"]
    df["roi_pct"] = df.apply(lambda r: r["net_profit"] / r["total_cost"] * 100 if r["total_cost"] > 0 else 0.0, axis=1)
    profit = df["net_profit"].clip(lower=0, upper=50) / 50 * 60
    roi = df["roi_pct"].clip(lower=0, upper=150) / 150 * 30
    resale = (df["estimated_resale_price"] > 0).astype(float) * 10
    df["opportunity_score"] = (profit + roi + resale).round().astype(int).clip(0, 100)
    return df
