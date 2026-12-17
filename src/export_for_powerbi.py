"""
Step 7: export the MySQL star schema to CSV files for Power BI.

Why: Power BI's built-in MySQL connector needs an extra driver (MySQL Connector/NET 8.0)
that often fails with the Microsoft Store version of Power BI. Exporting the same tables
from MySQL to CSV keeps MySQL as the single source of truth and always works.

Output: dashboard/data/<table>.csv, one file per MySQL table
Run from the project folder (after src/load_mysql.py):
    python src/export_for_powerbi.py
"""

from pathlib import Path
from urllib.parse import quote_plus
import os

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dashboard" / "data"
TABLES = ["dim_month", "dim_oem", "fact_oem_registrations", "fact_maker_registrations",
          "fact_forecast", "fact_supply_oem", "fact_supplier"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    load_dotenv(ROOT / ".env")
    url = (f"mysql+mysqlconnector://{os.getenv('MYSQL_USER', 'root')}:"
           f"{quote_plus(os.getenv('MYSQL_PASSWORD', ''))}@{os.getenv('MYSQL_HOST', 'localhost')}:"
           f"{os.getenv('MYSQL_PORT', '3306')}/{os.getenv('MYSQL_DATABASE', 'demand_to_delivery')}")
    engine = create_engine(url)
    for table in TABLES:
        df = pd.read_sql(f"SELECT * FROM {table}", engine)
        df.to_csv(OUT / f"{table}.csv", index=False)
        print(f"Exported {table}: {len(df)} rows")
    print(f"\nAll {len(TABLES)} tables are in dashboard/data/. Load them in Power BI with Get data > Text/CSV.")


if __name__ == "__main__":
    main()
