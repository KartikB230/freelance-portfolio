# Kartik Basrani — Freelance Portfolio & Live Demos

A zero-build, self-contained freelancing portfolio website with **4 working interactive proof-of-work demos**, **automated verification tests**, and a **ready-to-use Upwork & Fiverr Launch Kit**.

## Project Structure
```text
FreeLancing/
├── index.html                        # Main Freelancing Portfolio Website (dual Dark/Light theme)
├── css/styles.css                    # Responsive styling & theme tokens
├── js/main.js                        # Theme toggle, demo filters, quote brief builder
├── assets/
│   ├── kartik-photo.png
│   ├── Kartik_Basrani_Resume.pdf
│   └── IBM_Generative_AI_Engineering_Certificate.pdf
├── demos/
│   ├── landing-page/                 # Demo 01: Apex Dental Conversion Landing Page
│   │   ├── index.html / styles.css / app.js
│   │   └── tests/
│   │       ├── verify_site.mjs       # Zero-dependency Node verification suite
│   │       └── landing-page.spec.js  # Playwright E2E test showcase
│   ├── data-sql-analytics/           # Demo 02: Pure Python CSV Cleaner + SQLite + Inline SVG Report
│   │   ├── generate_messy_data.py
│   │   ├── clean_and_analyze.py
│   │   ├── sql/analytics_queries.sql
│   │   ├── data/raw_orders_messy.csv
│   │   └── output/                   # orders_cleaned.csv, quarantined_rows.csv, audit JSON, db, report.html
│   ├── sheets-automation/            # Demo 03: Google Sheets Invoice Automation Simulator
│   │   ├── index.html
│   │   └── invoice_automation.gs     # Production Google Apps Script
│   └── docs-sop/                     # Demo 04: REST API Docs, Print-Ready SOP & QA Showcase
│       └── index.html
└── profile-kit/
    ├── UPWORK_PROFILE.md             # Copy-ready profiles + 5 proposal templates
    ├── FIVERR_GIGS.md                # 4 SEO-ready Fiverr gigs with pricing tiers
    └── LAUNCH_CHECKLIST.md           # Free GitHub Pages deploy & anti-scam checklist
```

## Run Locally (Zero Dependencies)

### 1. Re-run the Python Data Cleaning & SQL Analytics Pipeline
Uses Python 3 standard library only (`csv`, `json`, `re`, `sqlite3`, `datetime`):
```powershell
python demos/data-sql-analytics/generate_messy_data.py
python demos/data-sql-analytics/clean_and_analyze.py
```

### 2. Run the Automated Site & Asset Verification Suite
Uses Node.js built-in test runner (`node:test`):
```powershell
node --test demos/landing-page/tests/verify_site.mjs
```

### 3. Preview Locally in a Browser
```powershell
python -m http.server 8080 --directory .
# Open http://127.0.0.1:8080/
```

## Verified Credentials
- **IBM Generative AI Engineering Professional Certificate** (Coursera — 16 Courses, Dec 14, 2026): https://coursera.org/verify/professional-cert/XVETQ2LBROHG
- **LinkedIn:** https://www.linkedin.com/in/kartik-basrani
- **GitHub:** https://github.com/KartikB230
- **Email:** kbasrani111@gmail.com
