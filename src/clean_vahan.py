"""
Step 3A + 3B: clean the VAHAN files and check them.

Input : data/raw/vahan_motorcar_maker_month_<year>.xlsx  (one file per year, never edited)
Output: data/clean/vahan_maker_month.csv   all car makers, one row per maker per month
        data/clean/oem_month.csv           Tata Motors, Mahindra and the industry total per month
        reports/cleaning_log.md            what was changed, how many rows, and why

Run from the project folder:
    python src/clean_vahan.py
"""

from pathlib import Path
import re
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so "import checks" works from any folder
import checks

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
CLEAN = ROOT / "data" / "clean"
REPORTS = ROOT / "reports"

YEARS = [2023, 2024, 2025, 2026]
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

# The files were downloaded on 2 Dec 2026, so December 2026 only has 1-2 days of data.
FIRST_INCOMPLETE_MONTH = "2026-12-01"

# Which VAHAN maker names belong to each OEM's passenger-car business.
# Left out on purpose: defence, tractor, last-mile and SML (trucks/buses) companies.
OEM_MAKERS = {
    "Tata Motors": [
        "TATA MOTORS PASSENGER VEHICLES LTD",
        "TATA PASSENGER ELECTRIC MOBILITY LTD",  # Tata's electric cars (Nexon EV, Punch EV...)
        "TATA MOTORS LTD",                         # older company name, small numbers
    ],
    "Mahindra": [
        "MAHINDRA & MAHINDRA LIMITED",
        "MAHINDRA ELECTRIC AUTOMOBILE LTD",        # Mahindra's electric SUVs (from 2025)
        "MAHINDRA ELECTRIC MOBILITY LIMITED",
    ],
}

log = []  # lines for the cleaning log


def note(text):
    print(text)
    log.append(text)


def to_number(series):
    """VAHAN writes numbers as text with Indian commas, e.g. '3,92,911'. Remove commas, convert to numbers."""
    return pd.to_numeric(series.astype(str).str.replace(",", "", regex=False).str.strip(), errors="coerce")


def read_year(year):
    """Read one VAHAN file: skip the 4 title/header rows, keep maker + 12 months + TOTAL."""
    path = RAW / f"vahan_motorcar_maker_month_{year}.xlsx"
    df = pd.read_excel(path, header=None, skiprows=4)
    df = df.iloc[:, 1:15]                      # column 0 is "S No", which we don't need
    df.columns = ["maker"] + MONTHS + ["file_total"]
    df["maker"] = df["maker"].astype(str).str.strip().str.upper()
    for col in MONTHS + ["file_total"]:
        df[col] = to_number(df[col])
    df["year"] = year
    return df


def main():
    CLEAN.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    note("# Cleaning log: VAHAN monthly MOTOR CAR registrations by maker\n")

    # 1. Read all years
    wide = pd.concat([read_year(y) for y in YEARS], ignore_index=True)
    note(f"- Read {len(YEARS)} files ({YEARS[0]}-{YEARS[-1]}): {len(wide)} maker-year rows.")

    # 2. Remove placeholder / test maker names (e.g. 'XYZ1' in the 2026 file)
    placeholder = wide["maker"].str.fullmatch(r"(XYZ|TEST|DUMMY)\d*")
    if placeholder.any():
        note(f"- Removed {int(placeholder.sum())} placeholder maker row(s): {sorted(wide.loc[placeholder, 'maker'].unique())}.")
    wide = wide[~placeholder]

    # 3. Check the file's own TOTAL column before reshaping (reconciliation)
    results = [checks.check_totals_match(wide[MONTHS].sum(axis=1), wide["file_total"], "raw files")]

    # 4. Reshape: 12 month columns -> one 'month' column (one row per maker per month)
    long = wide.melt(id_vars=["year", "maker"], value_vars=MONTHS,
                     var_name="month_name", value_name="registrations")
    long["month"] = pd.to_datetime(long["year"].astype(str) + "-" + long["month_name"], format="%Y-%b")
    note(f"- Reshaped month columns into rows: {len(long)} maker-month rows.")

    # 5. Drop the incomplete month
    incomplete = long["month"] >= FIRST_INCOMPLETE_MONTH
    note(f"- Dropped {int(incomplete.sum())} rows for December 2026 (files downloaded on 2 Dec 2026, month incomplete).")
    long = long[~incomplete]

    # 6. Combine any maker that appears twice in the same month (none expected)
    before = len(long)
    long = long.groupby(["month", "maker"], as_index=False)["registrations"].sum()
    if len(long) != before:
        note(f"- Combined {before - len(long)} duplicate maker-month rows.")

    long = long.sort_values(["maker", "month"]).reset_index(drop=True)
    long["data_label"] = "public"

    # 7. OEM view: Tata, Mahindra, and the whole industry (all car makers)
    maker_to_oem = {m: oem for oem, makers in OEM_MAKERS.items() for m in makers}
    long["oem"] = long["maker"].map(maker_to_oem)
    found = sorted(long.loc[long["oem"].notna(), "maker"].unique())
    note(f"- Mapped {len(found)} VAHAN maker names to 2 OEMs: {found}.")

    oem = long.dropna(subset=["oem"]).groupby(["month", "oem"], as_index=False)["registrations"].sum()
    industry = long.groupby("month", as_index=False)["registrations"].sum().assign(oem="Industry total")
    oem = pd.concat([oem, industry], ignore_index=True)
    totals = oem[oem["oem"] == "Industry total"].set_index("month")["registrations"]
    oem["share_of_industry_pct"] = (oem["registrations"] / oem["month"].map(totals) * 100).round(2)
    oem["data_label"] = "public"
    oem = oem.sort_values(["oem", "month"]).reset_index(drop=True)
    note(f"- Built OEM table: {oem['month'].nunique()} months x {oem['oem'].nunique()} series "
         f"({oem['month'].min():%b %Y} to {oem['month'].max():%b %Y}).")

    # 8. Data checks (the pipeline stops here if anything is wrong)
    results += [
        checks.check_no_missing_values(long, ["month", "maker", "registrations"], "maker table"),
        checks.check_unique(long, ["month", "maker"], "maker table"),
        checks.check_non_negative(long, "registrations", "maker table"),
        checks.check_unique(oem, ["month", "oem"], "OEM table"),
        checks.check_continuous_months(oem, "oem", "month", "OEM table"),
        checks.check_non_negative(oem, "registrations", "OEM table"),
    ]
    print()
    checks.run_checks(results)
    note("\n## Data checks\n")
    log.extend(("- PASS " if ok else "- FAIL ") + msg for ok, msg in results)

    # 9. Save
    long.drop(columns="oem").to_csv(CLEAN / "vahan_maker_month.csv", index=False)
    oem.to_csv(CLEAN / "oem_month.csv", index=False)
    (REPORTS / "cleaning_log.md").write_text("\n".join(log) + "\n", encoding="utf-8")
    print(f"\nSaved: data/clean/vahan_maker_month.csv ({len(long)} rows), "
          f"data/clean/oem_month.csv ({len(oem)} rows), reports/cleaning_log.md")

    # Quick look: yearly totals per OEM
    print("\nRegistrations per year:")
    print(oem.assign(year=oem["month"].dt.year).pivot_table(
        index="year", columns="oem", values="registrations", aggfunc="sum").to_string())


if __name__ == "__main__":
    main()
