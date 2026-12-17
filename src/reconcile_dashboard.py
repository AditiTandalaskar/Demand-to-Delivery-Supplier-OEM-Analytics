"""
Step 7G: reconcile the Power BI dashboard against MySQL.

Why: a dashboard is only trustworthy if its numbers match the source. This script
calculates every card on the 3 dashboard pages directly in SQL, so each Power BI card
can be compared with an independent calculation. If a card and this script disagree,
the cause is usually a missing relationship, a wrong filter or a wrong column type.

Output: the numbers printed in the terminal, and reports/dashboard_reconciliation.md
Run from the project folder (after src/load_mysql.py):
    python src/reconcile_dashboard.py
"""

from pathlib import Path
from urllib.parse import quote_plus
import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parent.parent
REPORT = ROOT / "reports" / "dashboard_reconciliation.md"

# (page, card label, SQL returning one number, how to show it)
CHECKS = [
    ("1 Demand", "Tata Motors cars, Jan-Nov 2026",
     """SELECT SUM(f.registrations) FROM fact_oem_registrations f
        JOIN dim_oem o ON o.oem_id = f.oem_id JOIN dim_month m ON m.month_id = f.month_id
        WHERE o.oem_name = 'Tata Motors' AND m.year = 2026""", "{:,.0f}"),
    ("1 Demand", "Mahindra cars, Jan-Nov 2026",
     """SELECT SUM(f.registrations) FROM fact_oem_registrations f
        JOIN dim_oem o ON o.oem_id = f.oem_id JOIN dim_month m ON m.month_id = f.month_id
        WHERE o.oem_name = 'Mahindra' AND m.year = 2026""", "{:,.0f}"),
    ("1 Demand", "Forecast error (MAPE), backtest",
     """SELECT AVG(ABS(actual - holt_winters) / actual) * 100 FROM fact_forecast
        WHERE kind = 'backtest'""", "{:.1f}%"),
    ("2 Fulfilment", "OTIF (on time, in full)",
     "SELECT AVG(otif) * 100 FROM fact_supply_oem", "{:.1f}%"),
    ("2 Fulfilment", "Fill rate (discs received / ordered)",
     "SELECT SUM(discs_received) / SUM(discs_ordered) * 100 FROM fact_supply_oem", "{:.1f}%"),
    ("2 Fulfilment", "Line utilisation (avg.)",
     "SELECT SUM(produced) / SUM(capacity_available) * 100 FROM fact_supplier", "{:.1f}%"),
    ("3 Risk", "Discs short (all months)",
     "SELECT SUM(short_discs) FROM fact_supplier", "{:,.0f}"),
    ("3 Risk", "Months with a shortage",
     "SELECT COUNT(*) FROM fact_supplier WHERE short_discs > 0", "{:,.0f}"),
    ("3 Risk", "Lowest OEM stock cover (days)",
     "SELECT MIN(stock_cover_days) FROM fact_supply_oem", "{:.1f}"),
]


def main():
    load_dotenv(ROOT / ".env")
    url = (f"mysql+mysqlconnector://{os.getenv('MYSQL_USER', 'root')}:"
           f"{quote_plus(os.getenv('MYSQL_PASSWORD', ''))}@{os.getenv('MYSQL_HOST', 'localhost')}:"
           f"{os.getenv('MYSQL_PORT', '3306')}/{os.getenv('MYSQL_DATABASE', 'demand_to_delivery')}")
    engine = create_engine(url)

    rows = []
    for page, label, sql, fmt in CHECKS:
        value = pd.read_sql(sql, engine).iloc[0, 0]
        rows.append((page, label, fmt.format(float(value))))

    width = max(len(label) for _, label, _ in rows)
    print("Dashboard numbers calculated directly in MySQL:\n")
    for page, label, shown in rows:
        print(f"  Page {page:<13} {label:<{width}}  {shown}")
    print("\nCompare each line with the matching card in Power BI. They should be equal.")

    lines = ["# Dashboard reconciliation (Step 7G)", "",
             "Every card on the Power BI dashboard, recalculated directly in MySQL by "
             "`src/reconcile_dashboard.py`. Each value must equal the card.", "",
             "| Page | Card | MySQL value |",
             "| --- | --- | --- |"]
    lines += [f"| {page} | {label} | {shown} |" for page, label, shown in rows]
    lines += ["", "Checked against the Power BI cards by hand: fill in the result "
              "(for example: all 9 cards match)."]
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Saved {REPORT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
