"""Exports the spend cube from spend.db as Qlik-ready CSVs (run pipeline.py first).

Star schema:
  Spend (fact)            one row per invoice line
  Suppliers (dimension)   supplier master with spend rank and tail flag per category
  PriceVariance           average price per item and business unit vs the best price
  Savings                 savings opportunity by category and lever
"""
import sqlite3, pandas as pd

con = sqlite3.connect("spend.db")
q = lambda s: pd.read_sql(s, con)

q("""SELECT invoice_id AS InvoiceID, invoice_date AS InvoiceDate, business_unit AS BusinessUnit,
            supplier_master AS Supplier, category AS Category, description AS Item,
            quantity AS Quantity, unit_price AS UnitPrice, amount_usd AS Spend,
            CASE WHEN po_number IS NULL THEN 'Non-PO' ELSE 'PO' END AS POStatus,
            CASE WHEN gl_category IS NULL THEN 'Machine learning' ELSE 'Customer GL' END AS CategorySource,
            category || '|' || description || '|' || business_unit AS PriceKey
     FROM spend_cube""").to_csv("qlik/data/spend.csv", index=False)

q("""WITH s AS (SELECT supplier_master, category, SUM(amount_usd) AS spend FROM spend_cube GROUP BY 1, 2)
     SELECT supplier_master AS Supplier,
            MIN(RANK) AS BestRankInAnyCategory,
            CASE WHEN MIN(RANK) <= 3 THEN 'Top 3 supplier' ELSE 'Tail supplier' END AS SupplierTier
     FROM (SELECT *, RANK() OVER (PARTITION BY category ORDER BY spend DESC) AS RANK FROM s)
     GROUP BY supplier_master""").to_csv("qlik/data/suppliers.csv", index=False)

q("""WITH p AS (SELECT category, description, business_unit, SUM(amount_usd) / SUM(quantity) AS avg_price,
                    SUM(quantity) AS qty FROM spend_cube WHERE quantity <= 10 GROUP BY 1, 2, 3),
          b AS (SELECT category, description, MIN(avg_price) AS best FROM p GROUP BY 1, 2)
     SELECT p.category || '|' || p.description || '|' || p.business_unit AS PriceKey,
            p.category AS PV_Category, p.description AS PV_Item, p.business_unit AS PV_BusinessUnit,
            ROUND(p.avg_price, 2) AS AvgPrice, ROUND(b.best, 2) AS BestPrice,
            ROUND(p.avg_price / b.best, 3) AS PriceIndex,
            ROUND((p.avg_price - b.best) * p.qty, 2) AS PriceSavings
     FROM p JOIN b USING (category, description)""").to_csv("qlik/data/price_variance.csv", index=False)

import json
r = json.load(open("results.json"))
rows = [{"Category": x["category"], "Lever": "Price harmonization", "SavingsOpportunity": x["savings_usd"]} for x in r["price_harmonization"]]
rows += [{"Category": x["category"], "Lever": "Supplier consolidation", "SavingsOpportunity": x["savings_usd"]} for x in r["supplier_consolidation"]]
pd.DataFrame(rows).to_csv("qlik/data/savings.csv", index=False)
print("wrote qlik/data: spend.csv, suppliers.csv, price_variance.csv, savings.csv")
