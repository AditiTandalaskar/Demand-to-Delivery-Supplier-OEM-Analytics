"""
Step 4: Exploratory data analysis (EDA).

Input : data/clean/oem_month.csv
Output: reports/figures/01..05_*.png   five charts
        reports/eda_findings.md        one finding per chart, numbers computed here

Run from the project folder:
    python src/eda.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")                # save charts to files without opening windows
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "reports" / "figures"
COLORS = {"Tata Motors": "#1f5fa8", "Mahindra": "#c0392b", "Industry total": "#555555"}
OEMS = ["Tata Motors", "Mahindra"]


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, dpi=150)
    plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ROOT / "data" / "clean" / "oem_month.csv", parse_dates=["month"])
    reg = df.pivot(index="month", columns="oem", values="registrations")
    share = df.pivot(index="month", columns="oem", values="share_of_industry_pct")
    findings = ["# EDA findings: monthly car registrations (VAHAN, Jan 2023 - Nov 2026)\n"]

    # 1. Trend: Tata vs Mahindra per month
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for oem in OEMS:
        ax.plot(reg.index, reg[oem], label=oem, color=COLORS[oem], linewidth=2)
    ax.set_title("Monthly car registrations: Tata Motors vs Mahindra")
    ax.set_ylabel("Registrations per month")
    ax.legend()
    ax.grid(alpha=0.3)
    save(fig, "01_monthly_trend.png")
    first, last = reg.loc["2023"].mean(), reg.loc["2026"].mean()
    findings.append(
        f"## 1. Trend\nAverage monthly registrations rose from {first['Tata Motors']:,.0f} (2023) to "
        f"{last['Tata Motors']:,.0f} (2026, Jan-Nov) for Tata Motors and from {first['Mahindra']:,.0f} to "
        f"{last['Mahindra']:,.0f} for Mahindra. Both grow, Mahindra faster.\n")

    # 2. Market share
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for oem in OEMS:
        ax.plot(share.index, share[oem], label=oem, color=COLORS[oem], linewidth=2)
    ax.set_title("Share of all car registrations in India (%)")
    ax.set_ylabel("Share of industry (%)")
    ax.legend()
    ax.grid(alpha=0.3)
    save(fig, "02_market_share.png")
    s23, s26 = share.loc["2023"].mean(), share.loc["2026"].mean()
    findings.append(
        f"## 2. Market share\nMahindra's share went from {s23['Mahindra']:.1f}% (2023 average) to "
        f"{s26['Mahindra']:.1f}% (2026); Tata Motors from {s23['Tata Motors']:.1f}% to {s26['Tata Motors']:.1f}%. "
        f"The gap between the two narrowed from {s23['Tata Motors'] - s23['Mahindra']:.1f} to "
        f"{s26['Tata Motors'] - s26['Mahindra']:.1f} percentage points.\n")

    # 3. Seasonality: each month as % of that year's average month
    full = reg[reg.index.year <= 2025]                       # full years only
    idx = full.div(full.groupby(full.index.year).transform("mean")) * 100
    season = idx.groupby(idx.index.month).mean()
    fig, ax = plt.subplots(figsize=(10, 4.5))
    width = 0.4
    months = range(1, 13)
    for i, oem in enumerate(OEMS):
        ax.bar([m + (i - 0.5) * width for m in months], season[oem], width, label=oem, color=COLORS[oem])
    ax.axhline(100, color="black", linewidth=0.8)
    ax.set_xticks(list(months), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_title("Seasonality: each month vs the year's average month (=100), 2023-2025")
    ax.set_ylabel("Index (100 = average month)")
    ax.legend()
    save(fig, "03_seasonality.png")
    names = {m: pd.Timestamp(2000, m, 1).strftime("%B") for m in months}
    top = season.mean(axis=1).sort_values(ascending=False)
    low = top.idxmin()
    findings.append(
        f"## 3. Seasonality\nThe strongest months are {names[top.index[0]]} ({top.iloc[0]:.0f}), "
        f"{names[top.index[1]]} ({top.iloc[1]:.0f}) and {names[top.index[2]]} ({top.iloc[2]:.0f}) "
        f"against an average month of 100; the weakest is {names[low]} ({top.min():.0f}). "
        f"Registrations follow the festive season (October-November) and a January rush.\n")

    # 4. Festive peak moves between October and November
    festive = reg[reg.index.month.isin([10, 11])]["Industry total"]
    peak = festive.groupby(festive.index.year).idxmax()
    lines = ", ".join(f"{y}: {d:%B}" for y, d in peak.items())
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for year in sorted(reg.index.year.unique()):
        part = reg.loc[str(year), "Industry total"]
        ax.plot(part.index.month, part.values / 1000, marker="o", label=str(year))
    ax.set_xticks(list(months), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_title("Industry registrations by month, one line per year: the festive peak moves")
    ax.set_ylabel("Registrations (thousands)")
    ax.legend()
    ax.grid(alpha=0.3)
    save(fig, "04_peak_month_by_year.png")
    findings.append(
        f"## 4. Festive peak shifts\nThe bigger of October and November was {lines}. The festive peak moves "
        f"between October and November with the Diwali date, so a forecast that assumes a fixed peak month "
        f"can be off by a month. This is a known limit to state with the forecast.\n")

    # 5. Year-on-year growth, Jan-Nov only (fair: 2026 has no December)
    jan_nov = reg[reg.index.month <= 11]
    yearly = jan_nov.groupby(jan_nov.index.year).sum()
    growth = yearly.pct_change() * 100
    fig, ax = plt.subplots(figsize=(10, 4.5))
    years = growth.index[1:]
    for i, col in enumerate(["Tata Motors", "Mahindra", "Industry total"]):
        ax.bar([y + (i - 1) * 0.27 for y in years], growth.loc[years, col], 0.27, label=col, color=COLORS[col])
    ax.axhline(0, color="black", linewidth=0.8)
    ax.set_xticks(list(years))
    ax.set_title("Year-on-year growth in registrations, Jan-Nov (%)")
    ax.set_ylabel("Growth vs previous year (%)")
    ax.legend()
    save(fig, "05_yoy_growth.png")
    g = growth.loc[years].round(1)
    findings.append(
        "## 5. Growth (Jan-Nov vs previous Jan-Nov)\n"
        + "\n".join(f"- {y}: Tata Motors {g.loc[y, 'Tata Motors']:+.1f}%, Mahindra {g.loc[y, 'Mahindra']:+.1f}%, "
                    f"industry {g.loc[y, 'Industry total']:+.1f}%" for y in years)
        + "\n")

    findings.append("## What this means for the supplier\nDemand is growing and seasonal: a brake-disc supplier "
                    "must plan capacity for festive peaks that are well above an average month, and for a peak "
                    "that can arrive in October or November.\n")
    (ROOT / "reports" / "eda_findings.md").write_text("\n".join(findings), encoding="utf-8")
    print("\n".join(findings))
    print("Saved 5 charts in reports/figures/ and reports/eda_findings.md")


if __name__ == "__main__":
    main()
