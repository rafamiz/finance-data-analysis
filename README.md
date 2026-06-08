# Finance Data Analysis — Retail Banking Transactions

An end-to-end data-analysis project on a synthetic retail-banking dataset
(~20,000 card transactions across 500 customers). It demonstrates a realistic
workflow: **messy raw data → SQL data-quality checks → data cleaning →
SQL analysis → visualisation**.

The pipeline is fully reproducible from a fixed random seed and runs with a
single command.

<p align="center">
  <img src="reports/figures/01_monthly_spend.png" width="48%" />
  <img src="reports/figures/02_spend_by_category.png" width="48%" />
</p>
<p align="center">
  <img src="reports/figures/05_category_heatmap.png" width="80%" />
</p>

---

## Why this project

It is built to showcase the skills that matter for a data / analytics role:

- **SQL** — schema design, aggregations, joins, window-style summaries and
  data-quality rules written as version-controlled `.sql` files.
- **Data cleaning** — handling missing values, duplicates, outliers,
  inconsistent labels and referential-integrity violations, with an auditable
  log of every transformation.
- **Data-quality checks** — automated, rule-based validation of the raw data
  before any analysis is trusted.
- **Python** — a clean, documented `pandas` pipeline.
- **Visualisation** — five publication-quality figures with a consistent house
  style.

## Headline results

| Metric | Value |
| --- | --- |
| Active customers | 500 |
| Settled transactions | 18,111 |
| Total spend | €1,574,965 |
| Average transaction | €86.96 |
| Period covered | 2023-01 → 2024-12 |
| Top category | **Travel** (€466,915) |

## Data-quality summary

The raw data ships with **974 deliberate issues**. Every one is caught by the
SQL checks and resolved in cleaning:

| Issue | Rows | Treatment |
| --- | ---: | --- |
| Missing transaction amount | 590 | Dropped |
| Zero / negative amount | 41 | Dropped |
| Extreme outliers (> €25k) | 25 | Dropped |
| Duplicate transaction IDs | 150 | De-duplicated |
| Unknown customer (orphan FK) | 60 | Dropped |
| Inconsistent category labels | 24 | Normalised |
| Missing credit score | 21 | Imputed (median) |
| Non-standard gender label | 63 | Standardised to M/F |

Full reports are written to [`reports/`](reports/).

## Project structure

```
finance-data-analysis/
├── run_pipeline.py            # one command runs the whole thing
├── sql/
│   ├── 01_schema.sql          # reference schema for the clean tables
│   ├── 02_data_quality_checks.sql
│   └── 03_analysis.sql        # named analysis queries
├── src/
│   ├── generate_data.py       # synthetic, seeded raw data
│   ├── build_database.py      # load raw CSVs into SQLite
│   ├── data_quality.py        # run SQL checks → report
│   ├── data_cleaning.py       # clean & validate → trusted tables
│   ├── analysis.py            # analysis SQL → figures
│   └── db.py                  # shared paths / SQL helpers
├── data/
│   ├── raw/                   # generated raw CSVs (with issues)
│   └── processed/             # cleaned CSVs
└── reports/
    ├── data_quality_report.md
    ├── analysis_summary.md
    └── figures/               # five PNG charts
```

## Quickstart

```bash
# 1. install dependencies
pip install -r requirements.txt

# 2. run the full pipeline (generate → check → clean → analyse → plot)
python run_pipeline.py
```

Outputs land in `data/`, `reports/` and `reports/figures/`.

## How it works

1. **Generate** — `generate_data.py` builds a seeded synthetic dataset and
   injects realistic data-quality problems.
2. **Load** — raw CSVs are loaded into a local SQLite database as `*_raw`
   tables.
3. **Check** — `02_data_quality_checks.sql` measures the issues; results are
   summarised in `reports/data_quality_report.md`.
4. **Clean** — `data_cleaning.py` applies each fix, logs it, and writes the
   trusted `customers` and `transactions` tables.
5. **Analyse** — `03_analysis.sql` runs against the clean tables and
   `analysis.py` renders the figures.

## Tech stack

Python · pandas · NumPy · SQL (SQLite) · matplotlib · seaborn

## License

[MIT](LICENSE)
