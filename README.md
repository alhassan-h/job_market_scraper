# Nigerian Job Market Data Scraper

A reliable, end-to-end data extraction pipeline that collects structured job-market data from Nigerian job boards for labor-market analysis.

## Features

- **Phase 1 - Navigation & Rendering**: Selenium-based browser automation with headless support and pagination
- **Phase 2 - Data Extraction**: BeautifulSoup HTML parsing with flexible selectors for Nigerian job sites
- **Phase 3 - Data Cleaning**: Pandas-based validation, standardization, and deduplication
- **Phase 4 - Export**: CSV and JSON output with timestamped filenames and metadata

## Requirements

- Python 3.8+
- Chrome/Chromium browser
- ChromeDriver (automatically managed)

## Installation

```bash
# Create virtual environment (optional but recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Basic Usage (Headless Mode - No Browser Window)
```bash
python scrape_jobs.py
```

### Show Browser Window
```bash
python scrape_jobs.py --no-headless
```

### Limit Pages Scraped
```bash
python scrape_jobs.py --max-pages 5
```

### Help
```bash
python scrape_jobs.py --help
```

## Output Files

| File               | Description                                   |
|--------------------|-----------------------------------------------|
| `outputs/jobs.csv` | Latest cleaned data in CSV format             |
| `outputs/jobs.json` | Latest cleaned data in JSON format           |
| `outputs/jobs_YYYYMMDD_HHMMSS.csv` | Timestamped CSV export        |
| `outputs/jobs_YYYYMMDD_HHMMSS.json` | Timestamped JSON export      |
| `outputs/metadata.json` | Extraction metadata and schema           |
| `data/raw/jobs_raw_*.json` | Raw extracted data (before cleaning)  |
| `data/processed/jobs_cleaned_*.json` | Cleaned data in JSON format |

## Data Schema

| Field | Type | Description |
|-------|------|-------------|
| `job_title` | string | Job title |
| `company_name` | string | Company name |
| `location` | string | Standardized location (Lagos, Abuja, etc.) |
| `job_type` | enum | remote/onsite/hybrid/unspecified |
| `posting_date` | date | Posted date (YYYY-MM-DD) |
| `application_deadline` | date | Deadline (YYYY-MM-DD) |
| `min_salary` | number | Minimum salary (NGN) |
| `max_salary` | number | Maximum salary (NGN) |
| `currency` | string | Currency code (NGN) |
| `experience_level` | enum | junior/mid/senior/lead/intern/unspecified |
| `job_description` | string | Job description text |
| `apply_url` | string | Application URL |
| `source_url` | string | Source job board URL |

## Configuration

Update `scraper/browser.py` to modify:
- Target URL (`CONFIG["target_url"]`)
- CSS selectors for job listings
- Pagination selectors
- Browser options

Update `scraper/extract.py` to modify:
- Site-specific selectors
- Date parsing patterns
- Salary parsing patterns

## Project Structure

```
job_market_scraper/
├── scrape_jobs.py          # Main pipeline orchestrator
├── scraper/
│   ├── browser.py          # Selenium navigation & pagination
│   ├── extract.py          # BeautifulSoup data extraction
│   └── clean.py            # Pandas data cleaning & validation
├── outputs/                # Cleaned data exports
├── data/
│   ├── raw/                # Raw extracted data
│   └── processed/          # Cleaned data storage
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## Troubleshooting

### ChromeDriver Issues
If ChromeDriver fails to initialize, ensure Chrome is installed and updated:
```bash
# Windows
winget install Google.Chrome

# Linux
sudo apt install chromium-browser
```

### Empty Results
- Check your internet connection
- Verify the target URL is accessible
- Try running with `--no-headless` to see the browser
- Update selectors in `scraper/browser.py` if the site structure changed

## License

MIT License
