# Procurement Spend Analytics

Turns messy procurement data into a clean spend cube and sizes savings opportunities, the same workflow a spend analytics implementation runs for a customer.

**All data is simulated** (24,000 invoice lines, 2 years, 6 business units, seeded so results reproduce exactly). A hidden answer key in the data is used only to score the matching and classification.

## Pipeline

1. **Clean (SQL, `clean.sql`):** trim, uppercase, and strip punctuation from supplier names and descriptions; drop invalid lines.
2. **Build a supplier master (`pipeline.py`):** strip legal suffixes (Inc, LLC, Corp, Ltd) and fuzzy-match typos and variants to one record per supplier.
3. **Classify spend (`pipeline.py`):** 55% of lines arrive with no category. A machine learning model trained on the customer's already-categorized lines fills in the rest.
4. **Size savings (SQL, `savings.sql`):** spend by category, purchases made without a PO, price harmonization across business units, and supplier consolidation in tail spend.
5. **Dashboard (`dashboard.py`):** headline numbers, spend and savings by category.
6. **Qlik Sense app (`qlik/`):** `export.py` writes a star schema (spend fact, supplier master, price variance, savings), `load_script.qvs` loads it with a master calendar, and `qlik/README.md` defines the master measures (set analysis) and 3 sheets.

## Results

| Step | Result |
|---|---|
| Supplier names | 3,297 raw variants, 1,004 after SQL cleaning, **98 supplier records** after fuzzy matching (100% correct against the answer key) |
| Fuzzy match tuning | Cutoff 0.92 left 10% of suppliers split; 0.88 matched all of them with no wrong merges; 0.82 started merging different suppliers |
| Classification | 13,112 uncategorized lines ($93M) classified at **98.3%** accuracy |
| Total spend | $167M across 10 categories |
| Bought without a PO | 18.2% of spend |
| Savings opportunity | **$13.2M (7.9% of spend):** $9.0M from paying the best business unit's price, $4.2M from consolidating tail suppliers at an assumed 8% |

## Run it

```bash
pip install -r requirements.txt
python generate.py     # writes data/invoices.csv
python pipeline.py     # writes spend.db and results.json
python dashboard.py    # writes dashboard.html
python qlik/export.py  # writes the Qlik-ready CSVs to qlik/data
```

## Limits

Simulated data. Price harmonization assumes every business unit could get the best unit's price, so treat it as an upper bound. The 8% consolidation savings is an assumption.
