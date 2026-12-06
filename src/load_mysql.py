"""
Step 3C: load the clean CSVs into MySQL.

Needs in .env:  MYSQL_HOST, MYSQL_PORT, MYSQL_USER, MYSQL_PASSWORD, MYSQL_DATABASE
Run from the project folder (after src/clean_vahan.py):
    python src/load_mysql.py
It creates the database if needed, rebuilds the tables (sql/schema.sql),
loads the data, runs the SQL checks (sql/checks.sql) and reconciles totals.
"""

from pathlib import Path
from urllib.parse import quote_plus
import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean"
SQL = ROOT / "sql"


def sql_statements(path):
    """Split a .sql file into single statements (comment lines removed)."""
    lines = [l for l in path.read_text(encoding="utf-8").splitlines() if not l.strip().startswith("--")]
    return [s.strip() for s in "\n".join(lines).split(";") if s.strip()]


def month_table(months):
    """Build dim_month from a list of month dates."""
    m = pd.DataFrame({"month_date": sorted(pd.to_datetime(months).unique())})
    m["month_id"] = m["month_date"].dt.year * 100 + m["month_date"].dt.month
    m["year"] = m["month_date"].dt.year
    m["month_num"] = m["month_date"].dt.month
    m["month_name"] = m["month_date"].dt.strftime("%b").str.upper()
    m["quarter"] = "Q" + m["month_date"].dt.quarter.astype(str)
    # Indian fiscal year runs April-March: Apr 2025-Mar 2026 = FY2026
    m["fiscal_year"] = "FY" + (m["year"] + (m["month_num"] >= 4).astype(int)).astype(str)
    m["month_date"] = m["month_date"].dt.date
    return m[["month_id", "month_date", "year", "month_num", "month_name", "quarter", "fiscal_year"]]


def main():
    load_dotenv(ROOT / ".env")
    user = os.getenv("MYSQL_USER", "root")
    password = quote_plus(os.getenv("MYSQL_PASSWORD", ""))   # quote_plus handles @ : # in passwords
    host = os.getenv("MYSQL_HOST", "localhost")
    port = os.getenv("MYSQL_PORT", "3306")
    database = os.getenv("MYSQL_DATABASE", "demand_to_delivery")
    server_url = f"mysql+mysqlconnector://{user}:{password}@{host}:{port}"

    # 1. Create the database if it doesn't exist
    with create_engine(server_url).begin() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{database}`"))
    engine = create_engine(f"{server_url}/{database}")
    print(f"Connected to MySQL database '{database}'.")

    # 2. Read the clean data
    oem = pd.read_csv(CLEAN / "oem_month.csv", parse_dates=["month"])
    makers = pd.read_csv(CLEAN / "vahan_maker_month.csv", parse_dates=["month"])
    forecast = pd.read_csv(ROOT / "data" / "derived" / "forecast.csv", parse_dates=["month"])
    supply = pd.read_csv(ROOT / "data" / "scenario" / "supply_oem_month.csv", parse_dates=["month"])
    supplier = pd.read_csv(ROOT / "data" / "scenario" / "supplier_month.csv", parse_dates=["month"])

    # dim_month covers history AND the forecast months
    dim_month = month_table(pd.concat([makers["month"], forecast["month"], supply["month"]]))
    dim_oem = pd.DataFrame({"oem_name": sorted(oem["oem"].unique())})
    dim_oem.insert(0, "oem_id", range(1, len(dim_oem) + 1))

    month_id = lambda s: s.dt.year * 100 + s.dt.month
    fact_oem = (oem.assign(month_id=month_id(oem["month"]))
                   .merge(dim_oem, left_on="oem", right_on="oem_name")
                   [["month_id", "oem_id", "registrations", "share_of_industry_pct", "data_label"]])
    fact_maker = (makers.assign(month_id=month_id(makers["month"]))
                        [["month_id", "maker", "registrations", "data_label"]])
    with_ids = lambda df: (df.assign(month_id=month_id(df["month"]))
                             .merge(dim_oem, left_on="oem", right_on="oem_name")
                             .drop(columns=["month", "oem", "oem_name"]))
    fact_forecast = with_ids(forecast)
    fact_supply = with_ids(supply)
    fact_supplier = supplier.assign(month_id=month_id(supplier["month"])).drop(columns=["month"])

    # 3. Rebuild tables and load
    with engine.begin() as conn:
        for stmt in sql_statements(SQL / "schema.sql"):
            conn.execute(text(stmt))
    for name, df in [("dim_month", dim_month), ("dim_oem", dim_oem),
                     ("fact_oem_registrations", fact_oem), ("fact_maker_registrations", fact_maker),
                     ("fact_forecast", fact_forecast), ("fact_supply_oem", fact_supply),
                     ("fact_supplier", fact_supplier)]:
        df.to_sql(name, engine, if_exists="append", index=False)
        print(f"Loaded {name}: {len(df)} rows")

    # 4. SQL checks: every query must return 0 rows
    print()
    failed = 0
    with engine.connect() as conn:
        for i, stmt in enumerate(sql_statements(SQL / "checks.sql"), start=1):
            rows = conn.execute(text(stmt)).fetchall()
            print(("PASS" if not rows else "FAIL") + f"  SQL check {i}: {len(rows)} rows")
            failed += bool(rows)

        # 5. Reconciliation: totals in MySQL = totals in the CSV
        db_total = conn.execute(text("SELECT SUM(registrations) FROM fact_maker_registrations")).scalar()
    csv_total = int(makers["registrations"].sum())
    ok = int(db_total) == csv_total
    print(("PASS" if ok else "FAIL") + f"  Reconciliation: MySQL total {int(db_total):,} vs CSV total {csv_total:,}")
    if failed or not ok:
        raise SystemExit("Some checks failed. Fix before going on.")
    print("\nAll SQL checks passed. Data is in MySQL.")


if __name__ == "__main__":
    main()
