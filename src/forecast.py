"""
Step 5: forecast car demand, then turn it into brake-disc requirements.

Input : data/clean/oem_month.csv       monthly registrations (public)
        excel/assumptions.xlsx         planning assumptions (scenario)
Output: data/derived/forecast.csv      backtest + 6-month forecast per OEM (derived)
        data/derived/part_demand.csv   brake discs the supplier must ship per month (derived)
        reports/figures/06_forecast.png
        reports/forecast_findings.md

Method (same idea as Project 1):
  1. Baseline: "same month last year" (seasonal naive).
  2. Holt-Winters: learns level + damped trend + yearly pattern (12 months).
  3. Backtest: hide the last 6 months, let both models predict them, compare with reality (MAPE).
  4. Keep the model with the lower MAPE; forecast the next 6 months with it.
Run from the project folder:
    python src/forecast.py
"""

from pathlib import Path
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing

warnings.filterwarnings("ignore")     # statsmodels prints fitting notes we don't need

ROOT = Path(__file__).resolve().parent.parent
DERIVED = ROOT / "data" / "derived"
FIG = ROOT / "reports" / "figures"
OEMS = ["Tata Motors", "Mahindra"]
TEST_MONTHS = 6       # backtest: hide the last 6 months
HORIZON = 6           # forecast the next 6 months


def mape(actual, predicted):
    """Mean absolute percentage error: on average, how many % off the forecast was."""
    actual, predicted = np.asarray(actual, float), np.asarray(predicted, float)
    return float(np.mean(np.abs(actual - predicted) / actual) * 100)


def seasonal_naive(history, steps):
    """Baseline: each future month = the same month one year earlier."""
    last_year = history.iloc[-12:].to_numpy()
    return np.array([last_year[i % 12] for i in range(steps)])


def holt_winters(history, steps):
    """Holt-Winters: level + damped trend + additive 12-month seasonality."""
    model = ExponentialSmoothing(history, trend="add", damped_trend=True, seasonal="add",
                                 seasonal_periods=12, initialization_method="estimated").fit()
    return model.forecast(steps).to_numpy()


def main():
    DERIVED.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    data = pd.read_csv(ROOT / "data" / "clean" / "oem_month.csv", parse_dates=["month"])
    series = data.pivot(index="month", columns="oem", values="registrations").asfreq("MS")
    a = pd.read_excel(ROOT / "excel" / "assumptions.xlsx").set_index("name")["value"]
    share = {"Tata Motors": a["supplier_share_tata"], "Mahindra": a["supplier_share_mahindra"]}
    lead = int(a["build_lead_months"])

    rows, scores, findings = [], [], ["# Forecast findings\n"]
    fig, axes = plt.subplots(len(OEMS), 1, figsize=(10, 7), sharex=True)

    for ax, oem in zip(axes, OEMS):
        s = series[oem]
        train, test = s.iloc[:-TEST_MONTHS], s.iloc[-TEST_MONTHS:]

        # Backtest: both models predict the hidden 6 months
        base_bt = seasonal_naive(train, TEST_MONTHS)
        hw_bt = holt_winters(train, TEST_MONTHS)
        base_mape, hw_mape = mape(test, base_bt), mape(test, hw_bt)
        winner = "Holt-Winters" if hw_mape <= base_mape else "Seasonal naive"
        err = min(hw_mape, base_mape)
        scores.append({"oem": oem, "baseline_mape": round(base_mape, 1),
                       "holt_winters_mape": round(hw_mape, 1), "chosen_model": winner})
        for m, act, b, h in zip(test.index, test, base_bt, hw_bt):
            rows.append({"month": m, "oem": oem, "kind": "backtest", "actual": act,
                         "baseline": round(b), "holt_winters": round(h)})

        # Final forecast on all data (one extra month, because the OEM builds a month ahead)
        steps = HORIZON + lead
        future = pd.date_range(s.index[-1] + pd.offsets.MonthBegin(), periods=steps, freq="MS")
        fc = holt_winters(s, steps) if winner == "Holt-Winters" else seasonal_naive(s, steps)
        for m, f in zip(future, fc):
            rows.append({"month": m, "oem": oem, "kind": "forecast", "forecast": round(f),
                         "low": round(f * (1 - err / 100)), "high": round(f * (1 + err / 100))})

        # Chart: history, backtest, forecast with a range
        ax.plot(s.index, s, color="black", label="Actual")
        ax.plot(test.index, hw_bt, "--", color="#1f5fa8", label=f"Holt-Winters backtest ({hw_mape:.1f}% MAPE)")
        ax.plot(test.index, base_bt, ":", color="grey", label=f"Baseline backtest ({base_mape:.1f}% MAPE)")
        ax.plot(future[:HORIZON], fc[:HORIZON], color="#c0392b", label="Forecast")
        ax.fill_between(future[:HORIZON], fc[:HORIZON] * (1 - err / 100), fc[:HORIZON] * (1 + err / 100),
                        color="#c0392b", alpha=0.15, label=f"Range (±{err:.1f}%)")
        ax.set_title(f"{oem}: monthly car registrations, backtest and 6-month forecast")
        ax.legend(fontsize=8, loc="upper left")
        ax.grid(alpha=0.3)

        findings.append(
            f"## {oem}\nBacktest on the last {TEST_MONTHS} months ({test.index[0]:%b %Y}-{test.index[-1]:%b %Y}): "
            f"Holt-Winters MAPE {hw_mape:.1f}% vs baseline {base_mape:.1f}%, so **{winner}** is used. "
            f"Next 6 months: {', '.join(f'{m:%b %Y} {f:,.0f}' for m, f in zip(future[:HORIZON], fc[:HORIZON]))}.\n")

    fig.tight_layout()
    fig.savefig(FIG / "06_forecast.png", dpi=150)
    plt.close(fig)

    out = pd.DataFrame(rows)
    out["data_label"] = "derived"
    out.to_csv(DERIVED / "forecast.csv", index=False)

    # Brake discs the supplier must ship: a car registered in month M is built in month M-1,
    # so discs for month M = forecast cars for month M+1 x discs per car x supplier's share.
    fc_only = out[out["kind"] == "forecast"].copy()
    parts = []
    for oem in OEMS:
        f = fc_only[fc_only["oem"] == oem].sort_values("month").reset_index(drop=True)
        for i in range(HORIZON):
            cars_next = f.loc[i + lead, "forecast"]
            parts.append({"month": f.loc[i, "month"], "oem": oem, "cars_built_for_next_month": cars_next,
                          "discs_per_vehicle": int(a["discs_per_vehicle"]), "supplier_share": share[oem],
                          "discs_needed": round(cars_next * a["discs_per_vehicle"] * share[oem])})
    parts = pd.DataFrame(parts)
    parts["data_label"] = "derived"
    parts.to_csv(DERIVED / "part_demand.csv", index=False)

    total = parts.groupby("month")["discs_needed"].sum()
    findings.append("## Brake discs the supplier must ship (both OEMs)\n"
                    + "\n".join(f"- {m:%b %Y}: {v:,.0f} discs" for m, v in total.items())
                    + f"\n\nAssumptions (excel/assumptions.xlsx): {int(a['discs_per_vehicle'])} discs per car, "
                    f"supplier share {share['Tata Motors']:.0%} of Tata and {share['Mahindra']:.0%} of Mahindra, "
                    f"built {lead} month before registration.\n")
    long_test = {oem: mape(series[oem].iloc[-12:], holt_winters(series[oem].iloc[:-12], 12)) for oem in OEMS}
    findings.append("## Limits\n- Harder test: hiding a whole year (Dec 2025-Nov 2026), Holt-Winters MAPE is "
                    + ", ".join(f"{o} {v:.1f}%" for o, v in long_test.items())
                    + ". 2026 jumped well above earlier years, which a model trained only on 2023-2025 "
                    "cannot know. Forecasts further ahead are less reliable.\n- The range is the backtest error (±MAPE) around the forecast, a simple rule, not a "
                    "statistical interval.\n- The festive peak moves between October and November (Step 4), so "
                    "Oct-Nov forecasts are the least reliable.\n- Registrations are a demand signal, not factory "
                    "production.\n")
    (ROOT / "reports" / "forecast_findings.md").write_text("\n".join(findings), encoding="utf-8")

    print(pd.DataFrame(scores).to_string(index=False))
    print("\n" + "\n".join(findings))
    print("Saved data/derived/forecast.csv, data/derived/part_demand.csv, reports/figures/06_forecast.png")


if __name__ == "__main__":
    main()
