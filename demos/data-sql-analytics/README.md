# E-Commerce Data Cleaner, SQL Analytics & Interactive Charts

A zero-dependency **Python 3 + SQLite + Interactive SVG Dashboard** portfolio project by **Kartik Basrani**.

## What It Demonstrates
- **Automated CSV Cleaning:** Handles duplicate `order_id` rows, mixed date formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `MM-DD-YYYY`, `Mon DD, YYYY`), messy currency strings (`$1,240.50`, `USD 89.99`, `€120`), inconsistent casing/whitespace, and missing fields.
- **Data Quarantine & Audit Trail:** Invalid rows (negative/zero quantities, corrupt prices, unparseable dates) are never silently dropped — they are routed to `output/quarantined_rows.csv` with explicit reasons.
- **SQLite Analytics:** Loads cleaned orders into an indexed SQLite database (`output/ecommerce.db`) and executes 5 documented SQL queries from `sql/analytics_queries.sql`.
- **Interactive HTML Dashboard:** Generates `output/report.html` with **3 inline SVG charts** (hover tooltips included), KPI cards, Before vs. After comparison, quarantined rows preview, and an interactive SQL Query Explorer. Runs 100% offline with no CDN dependencies.

## Quick Start
```bash
# 1. Generate messy sample CSV (optional — clean_and_analyze.py auto-generates if missing)
python generate_messy_data.py

# 2. Clean CSV, populate SQLite, run 5 SQL queries, and build output/report.html
python clean_and_analyze.py
```

## Outputs Generated
| File | Description |
| --- | --- |
| `data/raw_orders_messy.csv` | Raw synthetic input dataset with deliberate anomalies |
| `output/orders_cleaned.csv` | Standardized, deduplicated, analysis-ready CSV |
| `output/quarantined_rows.csv` | Rejected corrupt rows with explicit `quarantine_reason` |
| `output/cleaning_audit.json` | Machine-readable data quality & financial audit summary |
| `output/ecommerce.db` | Indexed SQLite database containing the `orders` table |
| `output/report.html` | Standalone interactive analytics & SVG charts report |
