"""
Step 6: supplier-OEM scenario and KPIs.

Real supplier orders, production, rejects and stock are never public, so this
step SIMULATES them from written rules and assumptions (label: scenario).
Demand is real where it exists (VAHAN actuals) and forecast after that.

Input : data/clean/oem_month.csv, data/derived/forecast.csv, excel/assumptions.xlsx
Output: data/scenario/supply_oem_month.csv   one row per OEM per month (orders, deliveries, stock, KPIs)
        data/scenario/supplier_month.csv     one row per month (capacity, production, rejects)
        reports/figures/07_capacity_vs_orders.png, 08_oem_stock.png
        reports/scenario_findings.md

The rules, month by month (M = the month discs are shipped):
  1. Order:     OEM orders = cars registered in M+1 x 2 discs x 40% supplier share.
  2. Capacity:  the line can machine 100,000 discs a month, minus small random downtime,
                minus two "events" (a machine breakdown, a quality problem) to test the plan.
  3. Produce:   produced = the smaller of total orders and available capacity.
  4. Reject:    about 2% fail inspection (random 1.5-2.5%), more in the quality-event month.
  5. Deliver:   good discs are shared between the OEMs in proportion to their orders.
  6. On time:   if the line runs above 95% of capacity, deliveries are late (no slack left).
  7. OEM stock: closing = opening + received - used; the OEM wants 7 days of use as safety stock.

Run from the project folder:
    python src/supply_scenario.py
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SCEN = ROOT / "data" / "scenario"
FIG = ROOT / "reports" / "figures"
OEMS = ["Tata Motors", "Mahindra"]
START = "2025-01-01"                 # first shipping month simulated
SEED = 42                            # fixed seed: the "random" parts are the same every run
LATE_ABOVE_UTILISATION = 0.95        # rule 6
BREAKDOWN = ("2026-03-01", 0.15)     # event: a machine breakdown takes 15% of capacity in Mar 2026
QUALITY_EVENT = ("2026-07-01", 0.06) # event: a casting problem pushes rejects to 6% in Jul 2026
PLAN_MARGIN = 0.01                   # supplier makes 1% extra on top of expected rejects


def load_demand():
    """Cars registered per month per OEM: actuals, then the forecast."""
    actual = pd.read_csv(ROOT / "data" / "clean" / "oem_month.csv", parse_dates=["month"])
    actual = actual[actual["oem"].isin(OEMS)][["month", "oem", "registrations"]].assign(source="actual")
    fc = pd.read_csv(ROOT / "data" / "derived" / "forecast.csv", parse_dates=["month"])
    fc = (fc[fc["kind"] == "forecast"][["month", "oem", "forecast"]]
          .rename(columns={"forecast": "registrations"}).assign(source="forecast"))
    return pd.concat([actual, fc], ignore_index=True)


def main():
    SCEN.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    a = pd.read_excel(ROOT / "excel" / "assumptions.xlsx").set_index("name")["value"]
    share = {"Tata Motors": a["supplier_share_tata"], "Mahindra": a["supplier_share_mahindra"]}
    discs, lead = a["discs_per_vehicle"], int(a["build_lead_months"])
    capacity, reject_base, safety_days = a["supplier_capacity_per_month"], a["reject_rate"], a["safety_stock_days"]

    demand = load_demand()
    cars = demand.pivot(index="month", columns="oem", values="registrations").sort_index()
    source = demand.pivot(index="month", columns="oem", values="source").sort_index()

    # 1. Orders: discs shipped in month M are for cars registered in month M+lead
    ship_months = [m for m in cars.index if m >= pd.Timestamp(START)
                   and m + pd.DateOffset(months=lead) in cars.index]
    orders = pd.DataFrame({oem: [round(cars.loc[m + pd.DateOffset(months=lead), oem] * discs * share[oem])
                                 for m in ship_months] for oem in OEMS}, index=ship_months)

    # 2-7. Simulate month by month (the supplier's line is shared by both OEMs)
    downtime = pd.Series(rng.uniform(0.0, 0.04, len(ship_months)).round(3), index=ship_months)
    downtime[pd.Timestamp(BREAKDOWN[0])] = BREAKDOWN[1]
    rejects = pd.Series(rng.uniform(reject_base - 0.005, reject_base + 0.005, len(ship_months)).round(4),
                        index=ship_months)
    rejects[pd.Timestamp(QUALITY_EVENT[0])] = QUALITY_EVENT[1]

    oem_stock = {}                 # discs in each OEM's store
    fg = 0                         # finished discs waiting at the supplier
    sup_rows, rows = [], []
    for m in ship_months:
        # Orders: what the OEM needs for next month's cars, plus top-up to its safety stock
        need, safety, order = {}, {}, {}
        for oem in OEMS:
            need[oem] = orders.loc[m, oem]
            safety[oem] = round(need[oem] * safety_days / 30)
            opening = oem_stock.get(oem, safety[oem])          # the scenario starts at safety stock
            oem_stock[oem] = opening
            order[oem] = max(need[oem] + safety[oem] - opening, 0)
        orders_total = sum(order.values())

        # Supplier: plan production to cover orders plus rejects (2%) and a 1% safety margin,
        # minus finished discs already waiting; never more than the line can make
        cap_avail = round(capacity * (1 - downtime[m]))
        planned = max(round(orders_total * (1 + reject_base + PLAN_MARGIN)) - fg, 0)
        produced = min(planned, cap_avail)
        rejected = round(produced * rejects[m])
        good = produced - rejected
        available = fg + good
        shipped = min(orders_total, available)
        fg = available - shipped
        utilisation = produced / cap_avail * 100
        on_time = utilisation <= LATE_ABOVE_UTILISATION * 100

        # Why short? capacity (demand above the line), downtime (lost capacity), quality (extra rejects)
        causes = {
            "Capacity (demand above line capacity)": max(planned - capacity, 0),
            "Machine downtime": max(min(planned, capacity) - cap_avail, 0),
            "Quality (extra rejected discs)": max(rejected - round(produced * reject_base), 0),
        }
        short_total = orders_total - shipped
        main_cause = max(causes, key=causes.get) if short_total > 0 else "No gap"

        sup_rows.append({"month": m, "capacity_nominal": capacity, "downtime_pct": downtime[m],
                         "capacity_available": cap_avail, "orders_total": orders_total,
                         "produced": produced, "reject_rate": rejects[m], "rejected": rejected,
                         "good": good, "shipped": shipped, "supplier_fg_stock": fg,
                         "utilisation_pct": round(utilisation, 1),
                         "demand_vs_capacity_pct": round(orders_total / capacity * 100, 1),
                         "on_time": on_time, "short_discs": short_total, "gap_cause": main_cause})

        for oem in OEMS:
            received = round(shipped * order[oem] / orders_total) if orders_total else 0
            opening = oem_stock[oem]
            closing_raw = opening + received - need[oem]
            oem_stock[oem] = max(closing_raw, 0)
            in_full = received >= order[oem]
            rows.append({
                "month": m, "oem": oem, "demand_source": source.loc[m + pd.DateOffset(months=lead), oem],
                "discs_needed": int(need[oem]), "discs_ordered": int(order[oem]), "discs_received": int(received),
                "fill_rate_pct": round(received / order[oem] * 100, 1) if order[oem] else 100.0,
                "in_full": in_full, "on_time": on_time, "otif": in_full and on_time,
                "opening_stock": int(opening), "closing_stock": int(oem_stock[oem]),
                "safety_stock": int(safety[oem]), "stock_cover_days": round(oem_stock[oem] / need[oem] * 30, 1),
                "below_safety_stock": oem_stock[oem] < safety[oem], "stockout_units": int(max(-closing_raw, 0)),
                "gap_cause": main_cause if not in_full else "No gap",
            })
    sup = pd.DataFrame(sup_rows)

    oem_df = pd.DataFrame(rows)
    oem_df["data_label"] = "scenario"
    sup["data_label"] = "scenario"
    oem_df.to_csv(SCEN / "supply_oem_month.csv", index=False)
    sup.to_csv(SCEN / "supplier_month.csv", index=False)

    # Checks: the scenario must obey its own rules
    assert (sup["produced"] <= sup["capacity_available"]).all(), "produced above capacity"
    assert (sup["rejected"] <= sup["produced"]).all(), "more rejects than production"
    assert (oem_df["discs_received"] <= oem_df["discs_ordered"] + 1).all(), "received more than ordered"
    assert (oem_df["closing_stock"] >= 0).all(), "negative stock"
    print("Scenario checks passed: produced <= capacity, rejects <= produced, received <= ordered, stock >= 0")

    # Charts
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(sup["month"], sup["orders_total"], width=20, color="#1f5fa8", label="Discs ordered (Tata + Mahindra)")
    ax.plot(sup["month"], sup["capacity_available"], color="#c0392b", marker="o", label="Capacity available")
    ax.axvline(pd.Timestamp("2026-11-15"), color="grey", linestyle="--", linewidth=1)
    ax.text(pd.Timestamp("2026-11-20"), ax.get_ylim()[1] * 0.97, "forecast →", fontsize=8, color="grey", va="top")
    ax.set_title("Brake-disc orders vs supplier capacity (scenario)")
    ax.set_ylabel("Discs per month")
    ax.legend(loc="lower left")
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "07_capacity_vs_orders.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(10, 4.5))
    for oem, color in zip(OEMS, ["#1f5fa8", "#c0392b"]):
        part = oem_df[oem_df["oem"] == oem]
        ax.plot(part["month"], part["stock_cover_days"], marker="o", color=color, label=f"{oem}: stock cover",
                linewidth=3 if oem == "Tata Motors" else 1.5)
    ax.axhline(safety_days, color="black", linestyle="--", linewidth=1, label=f"Safety stock ({safety_days:.0f} days)")
    ax.set_title("OEM brake-disc stock, in days of use (scenario; both OEMs overlap because short\ndeliveries are shared in proportion to orders)", fontsize=10)
    ax.set_ylim(0, safety_days + 1)
    ax.set_ylabel("Days of cover")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(FIG / "08_oem_stock.png", dpi=150)
    plt.close(fig)

    # KPIs and findings
    k = oem_df.groupby("oem").agg(otif_pct=("otif", "mean"), fill_rate_pct=("fill_rate_pct", "mean"),
                                  months_below_safety=("below_safety_stock", "sum"))
    k["otif_pct"] = (k["otif_pct"] * 100).round(1)
    k["fill_rate_pct"] = k["fill_rate_pct"].round(1)
    over = sup[sup["demand_vs_capacity_pct"] > 100]
    short_months = oem_df[~oem_df["in_full"]]
    causes = short_months.groupby("gap_cause")["month"].nunique().sort_values(ascending=False)

    f = ["# Supply scenario findings (scenario data: built from stated rules, not real company records)\n",
         f"Months simulated: {sup['month'].min():%b %Y} to {sup['month'].max():%b %Y} "
         f"({len(sup)} months; demand from VAHAN actuals, then the forecast).\n",
         "## Supplier\n"
         f"- Average capacity utilisation: {sup['utilisation_pct'].mean():.1f}%; average reject rate "
         f"{sup['reject_rate'].mean() * 100:.1f}%.\n"
         f"- Orders were above the line's full capacity in {len(over)} months: "
         + ", ".join(f"{m:%b %Y} ({p:.0f}%)" for m, p in zip(over["month"], over["demand_vs_capacity_pct"])) + ".\n",
         "## OEM\n" + "\n".join(f"- {o}: OTIF {r.otif_pct:.1f}%, average fill rate {r.fill_rate_pct:.1f}%, "
                                f"{int(r.months_below_safety)} months below safety stock" for o, r in k.iterrows()) + "\n",
         "## Why deliveries fell short\n"
         + "Short months: " + ", ".join(f"{m:%b %Y} ({c})" for m, c in
                                       zip(sup.loc[sup["short_discs"] > 0, "month"], sup.loc[sup["short_discs"] > 0, "gap_cause"]))
         + ".\n\n" + "\n".join(f"- {c}: {n} months" for c, n in causes.items()) + "\n",
         "## What the supplier should do\n- Build ahead before the peaks: produce extra discs in the months "
         "before October and January, when the line has spare capacity, and hold them as stock.\n"
         "- Add capacity for the peaks (an extra shift) or agree a second supplier for the excess.\n"
         "- Watch quality: one casting problem (6% rejects instead of about 2%) is enough to cause a short month.\n"]
    (ROOT / "reports" / "scenario_findings.md").write_text("\n".join(f), encoding="utf-8")
    print(k.to_string())
    print("\n" + "\n".join(f))
    print("Saved data/scenario/*.csv, reports/figures/07-08, reports/scenario_findings.md")


if __name__ == "__main__":
    main()
