import pandas as pd
from scanner.scoring import score_listings

def rank_niches(listings, selling_fees_pct=0.0, extra_cost=0.0, min_sample=3):
    """Rank observed category/brand segments; this is not a market-wide trend forecast."""
    if listings.empty:
        return pd.DataFrame()
    df = score_listings(listings, selling_fees_pct, extra_cost)
    df["niche"] = df["category"].fillna("Autre").astype(str)
    brand = df["brand"].fillna("").astype(str).str.strip()
    df.loc[brand != "", "niche"] = df.loc[brand != "", "niche"] + " · " + brand[brand != ""]
    grouped = df.groupby("niche", dropna=False).agg(
        annonces=("title", "count"),
        score_moyen=("opportunity_score", "mean"),
        benefice_median=("net_profit", "median"),
        roi_median=("roi_pct", "median"),
        prix_achat_median=("price", "median"),
    ).reset_index()
    grouped["fiabilite"] = grouped["annonces"].apply(lambda n: "Échantillon faible" if n < min_sample else "À comparer")
    grouped["indice_niche"] = (
        grouped["score_moyen"].clip(0, 100) * 0.65
        + grouped["annonces"].clip(upper=20) / 20 * 20
        + grouped["roi_median"].clip(0, 150) / 150 * 15
    ).round().astype(int).clip(0, 100)
    return grouped.sort_values(["indice_niche", "annonces"], ascending=False)
