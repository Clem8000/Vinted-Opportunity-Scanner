# Vinted Opportunity Scanner

Local-first dashboard for importing listing data from permitted sources, scoring resale opportunities and maintaining a refreshable opportunity feed.

## Features
- CSV upload and manual listing entry
- Watched inbox folder: new CSV files are detected automatically
- Automatic dashboard refresh every 30 seconds
- All-category feed with category and brand filters
- Estimated net profit, ROI and transparent score /100
- Exploratory niche ranking from the imported dataset
- Local SQLite storage, duplicate detection and CSV export

## Run locally (Python 3.10+)

```bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Automatic CSV inbox

Place new CSV files in `data/inbox/`. The dashboard checks this folder every 30 seconds while it is open. Each file content is fingerprinted so the same exact file is not imported twice. Files with missing required columns are skipped.

Required columns: `title`, `price`.

Optional columns: `brand`, `category`, `url`, `created_at`, `condition`, `shipping_cost`, `estimated_resale_price`.

A sample file is available at `data/sample_listings.csv`; copy it into `data/inbox/` to test the automatic import.

## Important data-source limitation

The inbox is a connector point, not a Vinted scraper. To obtain a continuous stream, connect an authorized API/provider or a data export workflow that is permitted by its source. This application does not bypass login, CAPTCHAs, anti-bot controls, rate limits or other platform protections. Live collection from all Vinted listings is not currently implemented.

The niche ranking describes only the dataset you have imported. It is not proof of market-wide demand, sales velocity or current trend momentum. Reliable momentum analysis needs dated historical listing observations and comparable completed-sale data.
