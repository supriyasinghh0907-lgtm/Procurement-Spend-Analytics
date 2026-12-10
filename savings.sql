-- spend_by_category: total spend, suppliers, and share bought without a purchase order
SELECT category,
       ROUND(SUM(amount_usd)) AS spend_usd,
       COUNT(DISTINCT supplier_master) AS suppliers,
       ROUND(100.0 * SUM(CASE WHEN po_number IS NULL THEN amount_usd ELSE 0 END) / SUM(amount_usd), 1) AS non_po_pct
FROM spend_cube
GROUP BY category
ORDER BY spend_usd DESC;

-- price_harmonization: savings if every business unit paid the lowest business unit's average price per item
WITH bu_price AS (
    SELECT category, description, business_unit,
           SUM(amount_usd) / SUM(quantity) AS avg_price, SUM(quantity) AS qty
    FROM spend_cube
    WHERE quantity <= 10
    GROUP BY category, description, business_unit
), best AS (
    SELECT category, description, MIN(avg_price) AS best_price
    FROM bu_price GROUP BY category, description
)
SELECT b.category,
       ROUND(SUM((b.avg_price - x.best_price) * b.qty)) AS savings_usd
FROM bu_price b JOIN best x USING (category, description)
GROUP BY b.category
ORDER BY savings_usd DESC;

-- supplier_consolidation: tail suppliers (outside the top 3 by spend) in each category, at an assumed 8% savings
WITH ranked AS (
    SELECT category, supplier_master, SUM(amount_usd) AS spend,
           RANK() OVER (PARTITION BY category ORDER BY SUM(amount_usd) DESC) AS rnk
    FROM spend_cube GROUP BY category, supplier_master
)
SELECT category,
       COUNT(*) AS tail_suppliers,
       ROUND(SUM(spend)) AS tail_spend_usd,
       ROUND(0.08 * SUM(spend)) AS savings_usd
FROM ranked WHERE rnk > 3
GROUP BY category
ORDER BY savings_usd DESC;

-- totals: headline numbers
SELECT ROUND(SUM(amount_usd)) AS total_spend_usd,
       ROUND(100.0 * SUM(CASE WHEN po_number IS NULL THEN amount_usd ELSE 0 END) / SUM(amount_usd), 1) AS non_po_pct,
       COUNT(DISTINCT supplier_master) AS suppliers
FROM spend_cube
