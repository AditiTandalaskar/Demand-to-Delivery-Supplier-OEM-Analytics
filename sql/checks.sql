-- Data checks in SQL. Each query must return 0 rows.
-- src/load_mysql.py runs them after loading and stops if any returns rows.

-- 1. Negative registrations
SELECT * FROM fact_oem_registrations WHERE registrations < 0;

-- 2. Months in the fact table missing from dim_month (orphans)
SELECT f.month_id FROM fact_oem_registrations f
LEFT JOIN dim_month m ON f.month_id = m.month_id
WHERE m.month_id IS NULL;

-- 3. A month where Tata + Mahindra are more than the whole industry (impossible)
SELECT f.month_id
FROM fact_oem_registrations f
JOIN dim_oem o ON f.oem_id = o.oem_id
GROUP BY f.month_id
HAVING SUM(CASE WHEN o.oem_name <> 'Industry total' THEN f.registrations ELSE 0 END)
     > SUM(CASE WHEN o.oem_name =  'Industry total' THEN f.registrations ELSE 0 END);

-- 4. Industry total does not equal the sum of all makers for that month (reconciliation)
SELECT f.month_id
FROM fact_oem_registrations f
JOIN dim_oem o ON f.oem_id = o.oem_id AND o.oem_name = 'Industry total'
JOIN (SELECT month_id, SUM(registrations) AS maker_sum
      FROM fact_maker_registrations GROUP BY month_id) s ON s.month_id = f.month_id
WHERE f.registrations <> s.maker_sum;
