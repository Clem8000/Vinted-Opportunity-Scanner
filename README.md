# Vinted Opportunity Scanner

Local-first dashboard for importing listing data from permitted sources, scoring resale opportunities and maintaining an opportunity feed.

## MVP
- CSV import and manual listing entry
- All-category feed with category and brand filters
- Estimated net profit, ROI and score /100
- Local SQLite storage, duplicate detection and CSV export

Data access must use an authorized API/provider, permitted exports or manual imports. This project does not bypass login, CAPTCHAs, anti-bot controls, rate limits or other platform protections. Continuous live collection depends on an authorized data source.

## Run locally (Python 3.10+)
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```

CSV required columns: title, price. Optional: brand, category, url, created_at, condition, shipping_cost, estimated_resale_price.