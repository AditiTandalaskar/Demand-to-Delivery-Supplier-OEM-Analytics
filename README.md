# Demand-to-Delivery: Supplier–OEM Analytics

**When vehicle demand changes, can the supplier deliver enough good parts on time, and where is the gap?**

This project follows one example component (a brake disc) from vehicle demand to delivery, and looks at both sides:

| Side | Questions answered |
|---|---|
| OEM (vehicle maker, e.g. Tata Motors, Mahindra) | How many vehicles will we build? How many parts do we need? Will we have enough stock? |
| Supplier (e.g. a Tier-1 brake supplier) | Can our capacity meet the orders? How many parts are rejected? Do we deliver on time and in full? |
| Shared | Which months carry shortage risk, and is the cause capacity, quality or late delivery? |

> Status: 🚧 In progress (December 2026)

---

## Data sources (all free)

Every table is labelled **public** (downloaded), **derived** (calculated from public data) or **scenario** (created for this project, with written assumptions).

| Source | What it gives | Label |
|---|---|---|
| VAHAN public dashboard | Monthly vehicle registrations by maker | Public |
| SIAM monthly press releases | Monthly industry production and domestic sales | Public |
| MoSPI Index of Industrial Production | Monthly motor-vehicle manufacturing index | Public |
| FRED API | Monthly India passenger car registrations index | Public |
| Assumptions table | Parts per vehicle, capacity, lead time, reject %, safety stock | Scenario |
| Supplier–OEM tables | Orders, production, rejects, deliveries, stock | Scenario |

Full details: [`data/source_log.csv`](data/source_log.csv)

> No real supplier–OEM order data is public. The supplier and delivery side is a clearly labelled **scenario**, built from stated assumptions.

---

## Pipeline

```
Collect (VAHAN, SIAM, MoSPI, FRED API, assumptions)
   → Clean and test (Python, pandas)
   → Store (MySQL, star schema)
   → Analyse (SQL KPIs, Python forecast)
   → Visualise (Power BI)
   → Share (GitHub)
```

---

## Repository structure

```
data/
  raw/          original downloads, never edited
  clean/        cleaned CSVs
  scenario/     generated supplier–OEM tables
notebooks/      step-by-step Jupyter notebooks
src/            reusable Python (cleaning, checks, API)
sql/            schema, load, KPI and check queries
excel/          assumptions table
dashboard/      Power BI file and PDF export
reports/        charts and screenshots
```

---

## How to run

1. Install Python 3.10+ and MySQL 8.
2. Install the libraries:
   ```
   python -m pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your free FRED API key and MySQL login.
4. Run the pipeline in order:
   ```
   python src/clean_vahan.py     # raw VAHAN files -> clean CSVs + checks + cleaning log
   python src/load_mysql.py      # clean CSVs -> MySQL star schema + SQL checks
   ```
   `notebooks/01_collect_fred.ipynb` shows the FRED API collection step.

---

## Findings

_To be added as the project progresses._

## Limitations

_To be added._

---

## Tools

Python (pandas, matplotlib, seaborn, statsmodels, requests) · MySQL · Excel · Power BI Desktop · Git and GitHub
