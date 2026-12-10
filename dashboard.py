"""Builds dashboard.html from results.json (run pipeline.py first)."""
import json
r = json.load(open("results.json"))
cat = r["spend_by_category"]; ph = {x["category"]: x["savings_usd"] for x in r["price_harmonization"]}
sc = {x["category"]: x["savings_usd"] for x in r["supplier_consolidation"]}
labels = [c["category"] for c in cat]
total_sav = sum(ph.values()) + sum(sc.values())
rows = "".join(f"<tr><td>{c['category']}</td><td>${c['spend_usd']/1e6:.1f}M</td><td>{c['suppliers']}</td><td>{c['non_po_pct']}%</td>"
               f"<td>${ph.get(c['category'],0)/1e6:.2f}M</td><td>${sc.get(c['category'],0)/1e6:.2f}M</td></tr>" for c in cat)
html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Spend Analytics</title>
<script src="https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js"></script>
<style>body{{font-family:Arial,sans-serif;max-width:1000px;margin:30px auto;color:#222}}h1{{color:#1F3864}}
.k{{display:flex;gap:16px;margin:16px 0}}.k div{{flex:1;border:1px solid #ddd;padding:12px;border-radius:6px}}.k b{{font-size:22px;display:block}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ddd;padding:7px}}th{{background:#1F3864;color:#fff}}</style></head><body>
<h1>Procurement Spend Analytics (simulated data)</h1>
<div class="k"><div><b>${r['total_spend_usd']/1e6:.0f}M</b>total spend</div><div><b>{r['raw_supplier_names']:,} to {r['supplier_master_records']}</b>supplier names to records</div>
<div><b>{r['classification_accuracy_pct']}%</b>accuracy classifying {r['uncategorized_lines']:,} uncategorized lines</div><div><b>${total_sav/1e6:.1f}M</b>savings opportunity</div></div>
<canvas id="c" height="120"></canvas>
<h2>Spend and savings by category</h2>
<table><tr><th>Category</th><th>Spend</th><th>Suppliers</th><th>Bought without PO</th><th>Price harmonization</th><th>Supplier consolidation</th></tr>{rows}</table>
<script>new Chart(document.getElementById('c'),{{type:'bar',data:{{labels:{json.dumps(labels)},datasets:[
{{label:'Price harmonization',data:{json.dumps([ph.get(l,0) for l in labels])},backgroundColor:'#1F3864'}},
{{label:'Supplier consolidation',data:{json.dumps([sc.get(l,0) for l in labels])},backgroundColor:'#7FA7D9'}}]}},
options:{{scales:{{x:{{stacked:true}},y:{{stacked:true}}}}}}}});</script></body></html>"""
open("dashboard.html", "w").write(html); print("wrote dashboard.html")
