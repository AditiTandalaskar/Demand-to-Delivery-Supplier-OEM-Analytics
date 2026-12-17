# Demand-to-Delivery: Supplier–OEM Analytics

**When vehicle demand changes, can the supplier deliver enough good parts on time, and where is the gap?**

This project follows one example component, a **brake disc**, from car demand at two vehicle makers (**Tata Motors** and **Mahindra**) to delivery by a component supplier. It uses **real public registration data** for the demand side and a clearly labelled **simulation** for the supply side, and brings everything together in a 3-page **Power BI** dashboard.

| Side | Questions answered |
|---|---|
| OEM (vehicle maker) | How many cars are we selling, and how many will we sell? Is our market share growing? |
| Supplier (Tier-1 brake-disc maker) | Can the line make what the OEMs order? How many discs are rejected? Do we deliver on time and in full? |
| Shared | Which months carry shortage risk, how close did the OEM come to running out, and what caused it? |

> **Status:** ✅ v1.0 complete (December 2026)

---

## Key findings

**Demand (real VAHAN data, Jan 2023 – Nov 2026)**
- **Mahindra nearly doubled** its monthly registrations (about 32,700 a month in 2023 → 58,600 in 2026) and now sells almost as many cars as Tata Motors (Jan–Nov 2026: **Tata 678,772**, **Mahindra 644,560**).
- **Mahindra's market share rose from 10.4% to 14.1%**; Tata Motors held at about 14–15%.
- Demand is **seasonal**: October is about 38% above an average month, with a second peak in January.

**Forecast (Holt-Winters, tested on 6 hidden months)**
- Average error (MAPE) **3.9% for Tata Motors** and **7.5% for Mahindra**, against 18–24% for a same-month-last-year baseline.
- Next 6 months: **55,000–75,000 cars a month** per OEM, peaking in **January 2027**.

**Supply (scenario: simulated supplier, Jan 2025 – May 2027)**
- The supplier delivers **98.4%** of all discs ordered, but only **69.0%** of OEM-months are **on time and in full (OTIF)**.
- The line is **82.2%** busy on average, but runs **above 95%** (late deliveries) in **7 of 29 months**, all around the September and December peaks or a machine breakdown.
- **41,331 discs** were short across **6 months**. **70%** of that came from demand above capacity in just **2 peak months**; machine downtime caused 24% and one quality problem 6%.
- The OEMs' disc stock fell to **2.1 days** of cover (target 7) in September 2025, but **never ran out**: safety stock absorbed every shortfall.

**Recommendation for the supplier:** plan for the peaks, not the average. Build about 20,000 discs of stock before September, add a temporary shift in September and December, and keep planned maintenance out of those months.

---

## Dashboard

Three pages, read left to right as one story: **Demand → Fulfilment → Risk**. Each page has 3 headline cards, 3 charts and a Key insights box. The file is [`dashboard/demand_to_delivery.pbix`](dashboard/demand_to_delivery.pbix) (Power BI Desktop) with a [PDF export](dashboard/demand_to_delivery.pdf).

**Page 1 – Demand:** registrations trend, demand forecast with its error range, market share by year
![Page 1: Demand](dashboard/page1_demand.png)

**Page 2 – Fulfilment:** OTIF, fill rate and utilisation; orders vs capacity; line utilisation against the 95% limit; rejected discs
![Page 2: Fulfilment](dashboard/page2_fulfilment.png)

**Page 3 – Risk:** discs short, short months and lowest stock cover; OEM stock vs safety stock; shortfall by cause; short months in detail
![Page 3: Risk](dashboard/page3_risk.png)

Every dashboard card was recalculated directly in SQL by [`src/reconcile_dashboard.py`](src/reconcile_dashboard.py): **all 9 match** ([report](reports/dashboard_reconciliation.md)).

---

## Data sources (all free)

Every table is labelled **public** (downloaded), **derived** (calculated from public data) or **scenario** (simulated for this project from written assumptions).

| Source | What it gives | Label |
|---|---|---|
| [VAHAN dashboard](https://vahan.parivahan.gov.in/vahan4dashboard/) | Monthly MOTOR CAR registrations by maker, Jan 2023 – Nov 2026 | Public |
| [FRED API](https://fred.stlouisfed.org/series/INDSLRTCR03IXOBSAM) | India passenger car registrations index (background check, ends early 2022) | Public |
| Forecast and part demand | Holt-Winters forecast; cars × 2 discs × 40% supplier share | Derived |
| [`excel/assumptions.xlsx`](excel/assumptions.xlsx) | Discs per car, supplier share, capacity, reject rate, safety stock | Scenario |
| Supplier–OEM tables | Orders, production, rejects, deliveries, stock | Scenario |

Full details: [`data/source_log.csv`](data/source_log.csv)

> No real supplier–OEM order, capacity or stock data is public, so the supply side is a **scenario** built from stated assumptions. It shows the method and the kind of insight, not a real company's numbers.

---

## Pipeline

```
1 Collect   VAHAN downloads + FRED API                    -> data/raw/ (never edited)
2 Clean     pandas + automatic checks                      -> data/clean/ + reports/cleaning_log.md
3 Store     MySQL star schema (2 dimension + 5 fact tables) + SQL checks
4 Explore   trend, market share, seasonality, growth       -> reports/eda_findings.md + 5 charts
5 Forecast  Holt-Winters vs baseline, 6-month backtest     -> data/derived/ + reports/forecast_findings.md
6 Simulate  supplier capacity, downtime, rejects, OEM stock -> data/scenario/ + reports/scenario_findings.md
7 Show      Power BI, 3 pages, DAX measures                -> dashboard/ + reconciliation report
```

Checks at every stage: 7 cleaning checks, SQL checks that must return zero rows, a MySQL-vs-CSV total check (16,505,235 registrations), and the dashboard reconciliation.

---

## Repository structure

```
data/
  raw/          original downloads, never edited
  clean/        cleaned VAHAN data
  derived/      forecast and part demand
  scenario/     simulated supplier–OEM tables
notebooks/      FRED API collection
src/            pipeline scripts and checks
sql/            schema, checks and KPI queries
excel/          assumptions table
dashboard/      Power BI file, PDF, screenshots and the CSVs it loads
reports/        findings, logs and charts
```

---

## How to run

1. Install Python 3.10+, MySQL 8 and (for the dashboard) Power BI Desktop.
2. Install the libraries:
   ```
   python -m pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your free FRED API key and MySQL login (`.env` is never committed).
4. Run the pipeline in order:
   ```
   python src/clean_vahan.py           # raw VAHAN files -> clean CSVs + checks + cleaning log
   python src/eda.py                   # EDA charts + findings
   python src/forecast.py              # backtest + 6-month forecast + disc demand
   python src/supply_scenario.py       # supplier simulation + KPIs
   python src/load_mysql.py            # everything -> MySQL star schema + SQL checks
   python src/export_for_powerbi.py    # MySQL tables -> dashboard/data/*.csv
   python src/reconcile_dashboard.py   # dashboard cards recalculated in SQL
   ```
5. Open `dashboard/demand_to_delivery.pbix` and click **Refresh**.

`notebooks/01_collect_fred.ipynb` shows the FRED API collection step.

---

## Limitations

- **Registrations are a proxy for demand.** They follow factory output with a short lag and include only what VAHAN records.
- **The supply side is simulated.** Capacity, orders, rejects and stock come from written assumptions (`excel/assumptions.xlsx`), not a real supplier.
- **The forecast uses only past demand**, with no prices, launches or policy changes. Its error range comes from 6 test months; a harder 12-month test was less accurate.
- **One part, one supplier and a fixed 40% share** keep the model simple; a real plan covers many parts and suppliers.
- Holt-Winters is fitted by an optimiser, so re-running on different library versions can change the last digit of a few numbers.

---

## Tools

Python (pandas, statsmodels, matplotlib, requests, SQLAlchemy) · MySQL · Excel · Power BI Desktop (DAX) · Git and GitHub
