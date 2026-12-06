-- Step 6: KPI queries. Run them in MySQL Workbench (database: demand_to_delivery).
-- Tables with data_label = 'scenario' are simulated from stated rules, not company records.

-- 1. OTIF and fill rate per OEM (On Time In Full: delivered on time AND the full quantity)
SELECT o.oem_name,
       ROUND(AVG(s.otif) * 100, 1)        AS otif_pct,
       ROUND(AVG(s.fill_rate_pct), 1)     AS avg_fill_rate_pct,
       SUM(s.below_safety_stock)          AS months_below_safety_stock
FROM fact_supply_oem s
JOIN dim_oem o ON o.oem_id = s.oem_id
GROUP BY o.oem_name;

-- 2. Supplier capacity utilisation and rejects per month
SELECT m.month_date, f.orders_total, f.capacity_available, f.produced,
       f.utilisation_pct, ROUND(f.reject_rate * 100, 2) AS reject_pct, f.short_discs, f.gap_cause
FROM fact_supplier f
JOIN dim_month m ON m.month_id = f.month_id
ORDER BY m.month_date;

-- 3. Shortage months and their main cause
SELECT m.month_date, f.short_discs, f.gap_cause
FROM fact_supplier f
JOIN dim_month m ON m.month_id = f.month_id
WHERE f.short_discs > 0
ORDER BY m.month_date;

-- 4. How many short months each cause explains
SELECT gap_cause, COUNT(*) AS months
FROM fact_supplier
WHERE short_discs > 0
GROUP BY gap_cause
ORDER BY months DESC;

-- 5. OEM stock cover (days) by month, with a warning label
SELECT m.month_date, o.oem_name, s.stock_cover_days,
       CASE WHEN s.stockout_units > 0   THEN 'Stock-out'
            WHEN s.below_safety_stock   THEN 'Below safety stock'
            ELSE 'OK' END AS stock_status
FROM fact_supply_oem s
JOIN dim_month m ON m.month_id = s.month_id
JOIN dim_oem o   ON o.oem_id   = s.oem_id
ORDER BY m.month_date, o.oem_name;

-- 6. Forecast vs actual in the backtest, with the error per month
SELECT m.month_date, o.oem_name, f.actual, f.holt_winters,
       ROUND(ABS(f.actual - f.holt_winters) / f.actual * 100, 1) AS error_pct
FROM fact_forecast f
JOIN dim_month m ON m.month_id = f.month_id
JOIN dim_oem o   ON o.oem_id   = f.oem_id
WHERE f.kind = 'backtest'
ORDER BY o.oem_name, m.month_date;

-- 7. Running total of discs shipped per OEM (window function)
SELECT m.month_date, o.oem_name, s.discs_received,
       SUM(s.discs_received) OVER (PARTITION BY o.oem_name ORDER BY m.month_date) AS running_total
FROM fact_supply_oem s
JOIN dim_month m ON m.month_id = s.month_id
JOIN dim_oem o   ON o.oem_id   = s.oem_id
ORDER BY o.oem_name, m.month_date;
