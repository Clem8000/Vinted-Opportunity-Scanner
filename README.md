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

## Connect an authorized JSON API

The app can also poll a JSON API that you are authorized to use. Configure these environment variables before starting Streamlit:

- `LISTING_API_URL`: HTTPS endpoint returning listing objects
- `LISTING_API_TOKEN`: optional bearer token
- `LISTING_API_ITEMS_KEY`: JSON key/path containing the list (default: `items`; ignored when the response itself is a list)
- `LISTING_API_POLL_SECONDS`: minimum time between polls (default: 300 seconds; minimum: 30)

Each listing object must contain `title` and `price`. It can also contain `brand`, `category`, `url`, `created_at`, `condition`, `shipping_cost` and `estimated_resale_price`. The app deduplicates by URL, or by title/brand/price/category when no URL is supplied.

Example Windows PowerShell setup (replace the placeholder with your provider's real authorized endpoint and token):

```powershell
$env:LISTING_API_URL="https://provider.example/api/listings"
$env:LISTING_API_TOKEN="YOUR_TOKEN"
$env:LISTING_API_ITEMS_KEY="items"
$env:LISTING_API_POLL_SECONDS="300"
streamlit run app.py
```

## Important data-source limitation

The inbox is a connector point, not a Vinted scraper. To obtain a continuous stream, connect an authorized API/provider or a data export workflow that is permitted by its source. This application does not bypass login, CAPTCHAs, anti-bot controls, rate limits or other platform protections. Live collection from all Vinted listings is not currently implemented.

The niche ranking describes only the dataset you have imported. It is not proof of market-wide demand, sales velocity or current trend momentum. Reliable momentum analysis needs dated historical listing observations and comparable completed-sale data.
