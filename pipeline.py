"""Procurement spend analytics pipeline.

1. Load raw invoices into SQLite and clean supplier names in SQL
2. Match supplier name variants to one supplier master (normalization + fuzzy match)
3. Classify uncategorized spend with a machine learning model trained on the
   lines the customer had already categorized
4. Size savings opportunities with SQL (see savings.sql)
Writes spend.db and results.json.
"""
import json, re, sqlite3, difflib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union

SUFFIXES = r"\b(INCORPORATED|INC|LLC|L L C|CORPORATION|CORP|COMPANY|CO|LIMITED|LTD)\b"


def canonical(name):
    n = re.sub(r"[^A-Z ]", " ", name.upper())
    n = re.sub(SUFFIXES, " ", n)
    return re.sub(r"\s+", " ", n).strip()


def main():
    con = sqlite3.connect("spend.db")
    pd.read_csv("data/invoices.csv").to_sql("invoices_raw", con, if_exists="replace", index=False)

    # step 1: SQL cleaning (trim, uppercase, strip punctuation)
    con.executescript(open("clean.sql").read())
    raw = pd.read_sql("SELECT DISTINCT supplier_name_raw, supplier_clean, true_supplier FROM invoices", con)

    # step 2: supplier master: strip legal suffixes, then fuzzy-match near duplicates
    raw["key"] = raw.supplier_clean.apply(canonical)
    names_after_sql_cleaning = int(raw.key.nunique())
    masters = []
    mapping = {}
    for key in sorted(raw.key.unique(), key=len):
        match = difflib.get_close_matches(key, masters, n=1, cutoff=0.88)
        mapping[key] = match[0] if match else key
        if not match:
            masters.append(key)
    raw["cluster"] = raw.key.map(mapping)
    # name each supplier record after its most common spelling, not the first one seen
    counts = pd.read_sql("SELECT supplier_name_raw, COUNT(*) AS n FROM invoices GROUP BY 1", con)
    raw = raw.merge(counts, on="supplier_name_raw")
    best = raw.groupby(["cluster", "key"]).n.sum().reset_index().sort_values("n").groupby("cluster").key.last()
    raw["supplier_master"] = raw.cluster.map(best).str.title()
    # score matching: each true supplier should map to exactly one master, and no master should mix suppliers
    pure = raw.groupby("supplier_master").true_supplier.nunique().eq(1).mean()
    complete = raw.groupby("true_supplier").supplier_master.nunique().eq(1).mean()
    raw[["supplier_name_raw", "supplier_master"]].to_sql("supplier_map", con, if_exists="replace", index=False)

    # step 3: classify uncategorized lines
    df = pd.read_sql("SELECT * FROM invoices", con)
    text = df.supplier_clean + " " + df.description.str.lower()
    labeled = df.gl_category.notna() & (df.gl_category != "")
    model = make_pipeline(make_union(TfidfVectorizer(ngram_range=(1, 2)),
                                     TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4))),
                          LogisticRegression(max_iter=2000, C=5))
    model.fit(text[labeled], df.gl_category[labeled])
    df["category"] = df.gl_category.where(labeled, pd.Series(model.predict(text), index=df.index))
    unl = ~labeled
    accuracy = (df.category[unl] == df.true_category[unl]).mean()
    df = df.merge(raw[["supplier_name_raw", "supplier_master"]], on="supplier_name_raw")
    df.drop(columns=["true_category", "true_supplier"]).to_sql("spend_cube", con, if_exists="replace", index=False)

    # step 4: savings opportunities
    out = {}
    for block in open("savings.sql").read().split(";"):
        block = block.strip()
        if not block.startswith("--"):
            continue
        name = block.splitlines()[0].strip("- ").split(":")[0]
        out[name] = pd.read_sql(block, con).to_dict(orient="records")

    results = {
        "invoice_lines": int(len(df)),
        "total_spend_usd": round(float(df.amount_usd.sum())),
        "raw_supplier_names": int(raw.supplier_name_raw.nunique()),
        "names_after_sql_cleaning": names_after_sql_cleaning,
        "supplier_master_records": int(raw.supplier_master.nunique()),
        "uncategorized_lines": int(unl.sum()),
        "uncategorized_spend_usd": round(float(df.amount_usd[unl].sum())),
        "true_suppliers": int(raw.true_supplier.nunique()),
        "master_purity_pct": round(100 * pure, 1),
        "supplier_completeness_pct": round(100 * complete, 1),
        "classification_accuracy_pct": round(100 * accuracy, 1),
        **out,
    }
    json.dump(results, open("results.json", "w"), indent=2)
    print(json.dumps({k: v for k, v in results.items() if not isinstance(v, list)}, indent=2))
    for k, v in out.items():
        print(k, v[:6])


if __name__ == "__main__":
    main()
