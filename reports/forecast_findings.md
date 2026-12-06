# Forecast findings

## Tata Motors
Backtest on the last 6 months (Jun 2026-Nov 2026): Holt-Winters MAPE 4.0% vs baseline 23.5%, so **Holt-Winters** is used. Next 6 months: Dec 2026 60,179, Jan 2027 73,884, Feb 2027 61,453, Mar 2027 66,811, Apr 2027 65,149, May 2027 58,761.

## Mahindra
Backtest on the last 6 months (Jun 2026-Nov 2026): Holt-Winters MAPE 6.8% vs baseline 17.9%, so **Holt-Winters** is used. Next 6 months: Dec 2026 54,455, Jan 2027 68,269, Feb 2027 60,227, Mar 2027 63,639, Apr 2027 64,098, May 2027 59,120.

## Brake discs the supplier must ship (both OEMs)
- Dec 2026: 113,722 discs
- Jan 2027: 97,344 discs
- Feb 2027: 104,360 discs
- Mar 2027: 103,397 discs
- Apr 2027: 94,305 discs
- May 2027: 91,484 discs

Assumptions (excel/assumptions.xlsx): 2 discs per car, supplier share 40% of Tata and 40% of Mahindra, built 1 month before registration.

## Limits
- Harder test: hiding a whole year (Dec 2025-Nov 2026), Holt-Winters MAPE is Tata Motors 23.2%, Mahindra 9.7%. 2026 jumped well above earlier years, which a model trained only on 2023-2025 cannot know. Forecasts further ahead are less reliable.
- The range is the backtest error (±MAPE) around the forecast, a simple rule, not a statistical interval.
- The festive peak moves between October and November (Step 4), so Oct-Nov forecasts are the least reliable.
- Registrations are a demand signal, not factory production.
