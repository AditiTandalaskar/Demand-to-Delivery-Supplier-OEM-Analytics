# Dashboard reconciliation (Step 7G)

Every card on the Power BI dashboard, recalculated directly in MySQL by `src/reconcile_dashboard.py`. Each value must equal the card.

| Page | Card | MySQL value |
| --- | --- | --- |
| 1 Demand | Tata Motors cars, Jan-Nov 2026 | 678,772 |
| 1 Demand | Mahindra cars, Jan-Nov 2026 | 644,560 |
| 1 Demand | Forecast error (MAPE), backtest | 5.7% |
| 2 Fulfilment | OTIF (on time, in full) | 69.0% |
| 2 Fulfilment | Fill rate (discs received / ordered) | 98.4% |
| 2 Fulfilment | Line utilisation (avg.) | 82.2% |
| 3 Risk | Discs short (all months) | 41,331 |
| 3 Risk | Months with a shortage | 6 |
| 3 Risk | Lowest OEM stock cover (days) | 2.1 |

Checked against the Power BI cards by hand on 17 Dec 2026: **all 9 cards match** (Tata 679K and Mahindra 645K are the card's rounded display of 678,772 and 644,560).
