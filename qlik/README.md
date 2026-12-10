# Qlik Sense App: Procurement Spend Analytics

Build this yourself in Qlik Sense (the free Qlik Cloud trial works). It takes about 1 to 2 hours. Every step below is something you should be able to explain in an interview.

## 1. Load the data

1. In Qlik Cloud, create a new app called **Procurement Spend Analytics**.
2. Upload the 4 files in `qlik/data` (spend.csv, suppliers.csv, price_variance.csv, savings.csv) to your personal space's DataFiles.
3. Open **Data load editor**, delete the default script, paste `load_script.qvs`, and click **Load data**.
4. Open **Data model viewer**. You should see a star schema with `Spend` in the middle, linked to Calendar (InvoiceDate), Suppliers (Supplier), PriceVariance (PriceKey), and Savings (Category). There should be no synthetic keys or circular references.

Expected totals after load: 24,000 invoice lines, $167.4M spend, 98 suppliers, $13.2M savings opportunity.

## 2. Master measures (Master items > Measures)

| Name | Expression | Format |
|---|---|---|
| Total Spend | `Sum(Spend)` | Money |
| Non-PO Spend % | `Sum({<POStatus={'Non-PO'}>} Spend) / Sum(Spend)` | Number, 0.0% |
| Supplier Count | `Count(DISTINCT Supplier)` | Number |
| Tail Spend % | `Sum({<SupplierTier={'Tail supplier'}>} Spend) / Sum(Spend)` | Number, 0.0% |
| Spend Classified by ML % | `Sum({<CategorySource={'Machine learning'}>} Spend) / Sum(Spend)` | Number, 0.0% |
| Savings Opportunity | `Sum(SavingsOpportunity)` | Money |
| Price Savings | `Sum(PriceSavings)` | Money |
| Spend This Year | `Sum({<Year={$(=Max(Year))}>} Spend)` | Money |
| Spend Last Year | `Sum({<Year={$(=Max(Year)-1)}>} Spend)` | Money |

## 3. Sheets

**Sheet 1: Spend Overview**
- Filter panes: Year, BusinessUnit, Category
- KPIs: Total Spend, Supplier Count, Non-PO Spend %, Savings Opportunity
- Bar chart: Total Spend by Category, sorted descending
- Line chart: Total Spend by YearMonth
- Treemap: Total Spend by Category, then Supplier

**Sheet 2: Supplier Analysis**
- Table: Supplier, SupplierTier, Total Spend, Count(DISTINCT Category), sorted by spend
- Combo chart (Pareto): Total Spend by Supplier as bars, plus cumulative share as a line (`RangeSum(Above(Sum(Spend), 0, RowNo())) / Sum(TOTAL Spend)`)
- KPI: Tail Spend %

**Sheet 3: Savings Opportunities**
- Stacked bar chart: Savings Opportunity by Category, stacked by Lever
- Pivot table: PV_Item down, PV_BusinessUnit across, measure `Avg(PriceIndex)`, with color by value (red above 1.10)
- KPI: Spend Classified by ML %, to show how much spend arrived uncategorized

## 4. Take screenshots

Export each sheet as an image (or take screenshots) into `qlik/screenshots/` and link them from the main README. That is the proof a recruiter can open.
