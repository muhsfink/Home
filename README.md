# PE & Real Estate Sponsor Contact Scraper

A Python CLI tool that scrapes **publicly available** data sources to build a database of verified contact information for small and mid-level private equity and real estate fund sponsors.

## Data Sources

| Source | What It Provides | Verification Level |
|--------|-----------------|-------------------|
| **SEC EDGAR / IAPD** | Registered investment advisers, AUM, CRD numbers, SEC file numbers | Verified (government source) |
| **SEC Form D Filings** | Private fund offerings, issuer contacts, offering amounts, fund types | Verified (government source) |
| **FINRA BrokerCheck** | Broker-dealer firms, registered representatives, branch offices | Verified (government source) |
| **Company Websites** | Team pages, email addresses, phone numbers, executive titles | Partial (public but unverified) |

## Installation

```bash
# Clone and install
git clone <repo-url>
cd Home

# Install with pip
pip install -e .

# Or install dependencies directly
pip install -r requirements.txt
```

## Usage

### Search for PE/RE sponsors by keyword

```bash
# General search across all sources
pe-scraper search "private equity real estate"

# Search specific sources
pe-scraper search "multifamily fund" -s sec_form_d

# Search and export to CSV
pe-scraper search "growth equity" -e csv

# Skip website enrichment for faster results
pe-scraper search "real estate fund" --no-enrich
```

### Targeted sponsor searches

```bash
# Search for PE sponsors (small/mid, <$5B AUM)
pe-scraper pe-sponsors

# Search for RE sponsors with custom AUM cap
pe-scraper re-sponsors --max-aum 1000000000

# Export results
pe-scraper pe-sponsors -e all
```

### Scrape a specific company website

```bash
pe-scraper scrape-site https://example-capital.com
```

### Export collected data

```bash
pe-scraper export -f csv      # CSV file
pe-scraper export -f json     # JSON file
pe-scraper export -f excel    # Excel spreadsheet
pe-scraper export -f all      # All formats
```

### Database operations

```bash
# View statistics
pe-scraper stats

# Look up firms in your database
pe-scraper lookup "blackstone"
```

### Options

```bash
pe-scraper --db custom.db search "query"   # Use custom database file
pe-scraper -v search "query"               # Verbose logging
```

## Project Structure

```
pe_scraper/
  __init__.py
  cli.py                    # Click CLI interface
  orchestrator.py           # Coordinates scrapers and deduplication
  models/
    contact.py              # Firm, ContactPerson, Address data models
  scrapers/
    base.py                 # Abstract base scraper
    sec_edgar.py            # SEC EDGAR / IAPD scraper
    sec_form_d.py           # SEC Form D filing scraper
    finra.py                # FINRA BrokerCheck scraper
    website_scraper.py      # Company website contact scraper
  utils/
    rate_limiter.py         # Rate-limited HTTP session with retry
    verification.py         # Email/phone validation, name normalization
  exports/
    storage.py              # SQLite storage + CSV/JSON/Excel export
```

## How It Works

1. **Search phase**: Queries SEC EDGAR (IAPD adviser database + Form D filings) and FINRA BrokerCheck for firms matching your search terms
2. **Enrichment phase**: For firms with CRD numbers or CIK identifiers, fetches detailed records (addresses, phone numbers, key personnel)
3. **Website enrichment**: Optionally scrapes each firm's website for team/contact pages to find email addresses and additional contacts
4. **Deduplication**: Normalizes company names and merges records from multiple sources into unified firm profiles
5. **Storage & Export**: Saves everything to a local SQLite database and can export to CSV, JSON, or Excel

## Key Features

- **Multi-source cross-referencing**: Combines data from SEC, FINRA, and company websites
- **Automatic deduplication**: Normalizes names and merges records from different sources
- **Contact verification**: Validates email addresses and phone numbers
- **Rate limiting**: Respectful scraping with randomized delays and retry logic
- **AUM filtering**: Target small (<$500M) and mid-level ($500M-$5B) sponsors
- **Rich CLI output**: Formatted tables with color-coded verification status
- **Multiple export formats**: CSV, JSON, and Excel

## Ethical Use

This tool only accesses **publicly available** data from government databases (SEC, FINRA) and public company websites. It includes:

- Rate limiting to avoid overwhelming servers
- Rotating user agents with proper identification
- Respect for robots.txt conventions
- No credential scraping or private data access

Use this tool responsibly and in compliance with applicable laws and terms of service.
