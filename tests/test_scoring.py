import pandas as pd
from scanner.analytics import rank_niches
from scanner.scoring import score_listings

def test_profit_and_roi_are_calculated():
    listings = pd.DataFrame([{
        "title": "Test item", "brand": "Brand", "category": "Shoes",
        "price": 20, "shipping_cost": 2, "estimated_resale_price": 50,
    }])
    result = score_listings(listings, selling_fees_pct=10)
    row = result.iloc[0]
    assert row["net_profit"] == 23
    assert round(row["roi_pct"], 2) == round(23 / 22 * 100, 2)
    assert 0 <= row["opportunity_score"] <= 100

def test_niche_ranking_returns_expected_columns():
    listings = pd.DataFrame([
        {"title": f"Item {i}", "brand": "Brand X", "category": "Shoes", "price": 10, "estimated_resale_price": 30}
        for i in range(4)
    ])
    result = rank_niches(listings)
    assert not result.empty
    assert result.iloc[0]["niche"] == "Shoes · Brand X"
    assert result.iloc[0]["annonces"] == 4
    assert "indice_niche" in result.columns
