"""Generates messy, realistic procurement data (simulated, seeded).

24,000 invoice lines over 2 years from 6 business units, with the problems
real customer spend data has: the same supplier spelled many ways, free-text
item descriptions, missing categories, different prices for the same item
across business units, and purchases made without a purchase order.
"""
import csv, random
from datetime import date, timedelta

SEED, N = 21, 24000
CATEGORIES = {
    "IT Hardware": ["laptop", "monitor 27in", "docking station", "keyboard and mouse set", "server rack unit"],
    "Software": ["annual license renewal", "saas subscription seats", "security software license", "cloud storage plan"],
    "Logistics": ["freight ltl shipment", "parcel delivery", "ocean container freight", "expedited air freight"],
    "MRO": ["safety gloves box", "replacement bearing", "hydraulic hose", "lubricant drum", "pump repair kit"],
    "Packaging": ["corrugated boxes", "stretch wrap roll", "pallet wood", "foam inserts", "shipping labels"],
    "Raw Materials": ["steel coil", "aluminum sheet", "resin pellets", "copper wire spool"],
    "Professional Services": ["consulting hours", "legal review", "audit services", "contract staffing hours"],
    "Facilities": ["janitorial services", "hvac maintenance", "security guard services", "waste removal"],
    "Travel": ["airfare", "hotel stay", "car rental", "conference registration"],
    "Marketing": ["trade show booth", "printed brochures", "digital ad campaign", "promotional items"],
}
BASE_PRICE = {"Raw Materials": 4200, "IT Hardware": 900, "Software": 2600, "Logistics": 1100, "MRO": 180,
              "Packaging": 320, "Professional Services": 3400, "Facilities": 1500, "Travel": 650, "Marketing": 1800}
STEMS = ["Acme", "Northwind", "Globex", "Initech", "Umbrella", "Stark", "Wayne", "Wonka", "Hooli", "Vandelay",
         "Pied Piper", "Soylent", "Cyberdyne", "Tyrell", "Gringotts", "Oscorp", "Massive Dynamic", "Aperture",
         "Blue Sun", "Monarch", "Prestige", "Sterling", "Summit", "Pioneer", "Atlas", "Keystone", "Liberty",
         "Granite", "Evergreen", "Harbor"]
DESCRIPTOR = ["Industries", "Group", "Supply", "Logistics", "Solutions", "Systems", "Partners", "Manufacturing"]
LEGAL = ["Inc", "LLC", "Corp", "Co", "Ltd"]
VAGUE = ["misc charges", "services per contract", "invoice see attached", "monthly charges", "net 30 invoice"]
BUS = ["North America Ops", "EMEA Ops", "APAC Ops", "Corporate", "R&D", "Manufacturing"]


LEGAL_VARIANTS = {"Inc": ["Inc", "Inc.", ", Inc.", "Incorporated", ""], "LLC": ["LLC", "L.L.C.", ", LLC", ""],
                  "Corp": ["Corp", "Corp.", "Corporation", ""], "Co": ["Co", "Co.", "Company", ""],
                  "Ltd": ["Ltd", "Ltd.", "Limited", ""]}


def messy(name, rng):
    base, legal = name.rsplit(" ", 1)
    v = (base + " " + rng.choice(LEGAL_VARIANTS[legal])).replace(" ,", ",").strip()
    if rng.random() < 0.08:                      # typo: drop or double one letter
        k = rng.randint(1, len(base) - 2)
        v = v.replace(base, base[:k] + base[k + 1:] if rng.random() < 0.5 else base[:k] + base[k] + base[k:], 1)
    return rng.choice([v, v, v.upper(), v.lower(), v.replace(" ", "  ")])


def main():
    rng = random.Random(SEED)
    suppliers, used = [], set()
    for cat in CATEGORIES:
        for _ in range(rng.randint(8, 16)):
            stem, desc = rng.choice(STEMS), rng.choice(DESCRIPTOR)
            if (stem, desc) in used:
                continue
            used.add((stem, desc))
            name = f"{stem} {desc} {rng.choice(LEGAL)}"
            suppliers.append((name, cat))
            if rng.random() < 0.3:                   # some suppliers sell into a second category
                suppliers.append((name, rng.choice([c for c in CATEGORIES if c != cat])))
    weights = [rng.paretovariate(1.2) for _ in suppliers]          # a few suppliers get most spend
    bu_markup = {bu: rng.uniform(0.92, 1.18) for bu in BUS}         # some BUs pay more for the same items
    rows = []
    for i in range(N):
        name, cat = rng.choices(suppliers, weights=weights)[0]
        item = rng.choice(CATEGORIES[cat])
        bu = rng.choice(BUS)
        qty = rng.randint(1, 20)
        price = round(BASE_PRICE[cat] * rng.uniform(0.85, 1.15) * bu_markup[bu] / (4 if qty > 10 else 1), 2)
        on_po = rng.random() > 0.18
        rows.append({
            "invoice_id": f"INV-{i + 1:06d}",
            "invoice_date": (date(2024, 1, 1) + timedelta(days=rng.randint(0, 729))).isoformat(),
            "business_unit": bu,
            "supplier_name_raw": messy(name, rng),
            "description": (rng.choice(VAGUE) if rng.random() < 0.15 else
                            (item if rng.random() > 0.3 else item.upper()) + rng.choice(["", " - urgent", " per quote", ""])),
            "gl_category": cat if rng.random() > 0.55 else "",          # 55% of lines arrive uncategorized
            "true_category": cat,                                        # hidden answer key, used only to score
            "true_supplier": name,                                       # hidden answer key, used only to score
            "quantity": qty,
            "unit_price": price,
            "amount_usd": round(qty * price, 2),
            "po_number": f"PO-{rng.randint(10000, 99999)}" if on_po else "",
        })
    with open("data/invoices.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    print(f"wrote {len(rows)} invoice lines, {len(suppliers)} real suppliers")


if __name__ == "__main__":
    main()
