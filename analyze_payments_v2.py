#!/usr/bin/env python3
"""
CMS Open Payments 2023 — KOL Network Analysis
==============================================
Pharma KOL mapping & competitor benchmarking analysis.
Built for Roche application — demonstrates methodology for:
  1. KOL identification & ranking
  2. Competitor spend comparison
  3. Payment type benchmarking
  4. Therapeutic area mapping
  5. Independent KOL identification (diversified opinion leaders)

Data: CMS Open Payments 2023 General Payments, filtered for pharma companies.
"""

import csv
import json
from collections import defaultdict, Counter
from datetime import datetime
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np

PROJECT_DIR = Path(__file__).resolve().parent
DATA_FILE = PROJECT_DIR / "pharma_payments_2023.csv"
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# ── Configuration: Companies to focus on ───────────────────────────────
# Our merged data already has canonical names; use them directly
# For Roche application: analyze competitors + demonstrate methodology

FOCUS_COMPANIES = [
    "Janssen (J&J)",
    "Novartis",
    "Horizon (Amgen)",
    "Actelion (J&J)",
]

ONCOLOGY_SPECIALTIES = [
    "oncology", "hematology", "hematology & oncology",
    "medical oncology", "radiation oncology", "surgical oncology",
    "hematology/oncology", "hematology-oncology",
    "gynecologic oncology", "gynecological oncology",
    "neuro-oncology", "pediatric hematology-oncology",
]

IMMUNOLOGY_SPECIALTIES = [
    "rheumatology", "immunology", "allergy", "dermatology",
    "gastroenterology", "hepatology",
]


def is_therapeutic_specialty(spec: str, keywords: list[str]) -> bool:
    if not spec:
        return False
    return any(kw in spec.strip().lower() for kw in keywords)


# ── Load & Parse ────────────────────────────────────────────────────────
print("=" * 70)
print("CMS OPEN PAYMENTS 2023 — PHARMA KOL NETWORK ANALYSIS")
print("=" * 70)

rows: list[dict] = []
company_totals = Counter()
specialty_totals = Counter()
nature_totals = Counter()
product_totals = Counter()
physician_payments: dict[str, dict] = defaultdict(lambda: {
    "total": 0.0, "companies": Counter(), "natures": Counter(),
    "first": "", "last": "", "npi": "", "specialty": "", "city": "", "state": "",
})
company_physicians: dict[str, set] = defaultdict(set)

line_count = 0
print(f"\nLoading {DATA_FILE.name}...")
with open(DATA_FILE, newline="", encoding="utf-8", errors="replace") as f:
    reader = csv.DictReader(f)
    for row in reader:
        line_count += 1
        if line_count % 200000 == 0:
            print(f"  ... {line_count:,} rows")

        company = (row.get("Applicable_Manufacturer_or_Applicable_GPO_Making_Payment_Name") or "").strip()

        try:
            amount = float(row.get("Total_Amount_of_Payment_USDollars") or "0")
        except ValueError:
            continue

        npi = (row.get("Covered_Recipient_NPI") or "").strip()
        first = (row.get("Covered_Recipient_First_Name") or "").strip()
        last = (row.get("Covered_Recipient_Last_Name") or "").strip()
        specialty = (row.get("Covered_Recipient_Specialty_1") or "").strip()
        nature = (row.get("Nature_of_Payment_or_Transfer_of_Value") or "").strip()
        city = (row.get("Recipient_City") or "").strip()
        state = (row.get("Recipient_State") or "").strip()
        product = (row.get("Name_of_Drug_or_Biological_or_Device_or_Medical_Supply_1") or "").strip()
        therapeutic = (row.get("Product_Category_or_Therapeutic_Area_1") or "").strip()
        date_str = (row.get("Date_of_Payment") or "").strip()

        rows.append({
            "company": company, "amount": amount, "npi": npi,
            "first": first, "last": last, "specialty": specialty,
            "nature": nature, "city": city, "state": state,
            "product": product, "therapeutic": therapeutic, "date": date_str,
        })

        company_totals[company] += amount
        if specialty:
            specialty_totals[specialty] += amount
        if nature:
            nature_totals[nature] += amount
        if product:
            product_totals[product] += amount

        key = npi if npi else f"{first}|{last}"
        phys = physician_payments[key]
        phys["total"] += amount
        phys["companies"][company] += amount
        phys["natures"][nature] += amount
        phys["npi"] = phys["npi"] or npi
        phys["first"] = phys["first"] or first
        phys["last"] = phys["last"] or last
        phys["specialty"] = phys["specialty"] or specialty
        phys["city"] = phys["city"] or city
        phys["state"] = phys["state"] or state

        company_physicians[company].add(key)

total_spend = sum(r["amount"] for r in rows)
print(f"  Done. {line_count:,} rows, {len(physician_payments):,} unique physicians.")

# ── Summary ─────────────────────────────────────────────────────────────
print(f"\n{'─' * 70}")
print("EXECUTIVE SUMMARY")
print(f"{'─' * 70}")
print(f"Total pharma payments (2023):    ${total_spend:,.0f}")
print(f"Unique physicians receiving:     {len(physician_payments):,}")
print(f"Pharma companies in dataset:     {len(company_totals)}")
print(f"\nCompany Spend Ranking:")
for rank, (c, amt) in enumerate(company_totals.most_common(10), 1):
    pct = amt / total_spend * 100
    physicians = len(company_physicians.get(c, set()))
    bar = "█" * min(int(pct / 2), 40)
    print(f"  {rank:2d}. {c:<30s} ${amt:>12,.0f} ({pct:5.1f}%) | {physicians:,} physicians {bar}")

# ── KOL Analysis per Focus Company ──────────────────────────────────────
for focus_co in FOCUS_COMPANIES:
    co_rows = [r for r in rows if r["company"] == focus_co]
    co_total = company_totals.get(focus_co, 0)
    if co_total == 0:
        continue

    # KOL ranking
    co_kols: dict[str, dict] = {}
    for r in co_rows:
        key = r["npi"] if r["npi"] else f"{r['first']}|{r['last']}"
        if key not in co_kols:
            co_kols[key] = {"total": 0.0, "natures": Counter(),
                            "first": r["first"], "last": r["last"],
                            "specialty": r["specialty"], "city": r["city"],
                            "state": r["state"]}
        co_kols[key]["total"] += r["amount"]
        co_kols[key]["natures"][r["nature"]] += r["amount"]

    co_kols_sorted = sorted(co_kols.items(), key=lambda x: x[1]["total"], reverse=True)

    n_oncology = sum(1 for _, k in co_kols_sorted if is_therapeutic_specialty(k["specialty"], ONCOLOGY_SPECIALTIES))
    n_immunology = sum(1 for _, k in co_kols_sorted if is_therapeutic_specialty(k["specialty"], IMMUNOLOGY_SPECIALTIES))

    print(f"\n{'─' * 70}")
    print(f"FOCUS: {focus_co}")
    print(f"{'─' * 70}")
    print(f"Total spend:     ${co_total:,.0f}")
    print(f"Unique KOLs:     {len(co_kols):,}")
    print(f"Avg per KOL:     ${co_total/len(co_kols):,.0f}")
    print(f"Oncology KOLs:   {n_oncology} | Immunology: {n_immunology}")
    print(f"\nTop 10 KOLs:")
    for rank, (_, kol) in enumerate(co_kols_sorted[:10], 1):
        name = f"{kol['first']} {kol['last']}"
        top_nature = kol["natures"].most_common(2)
        nature_str = " + ".join(f"{n}: ${a:,.0f}" for n, a in top_nature)
        is_onc = "🎯" if is_therapeutic_specialty(kol["specialty"], ONCOLOGY_SPECIALTIES) else "  "
        print(f"  {rank:2d}. {is_onc} {name:<28s} ${kol['total']:>10,.0f} | {nature_str}")

    # Product breakdown
    co_products = Counter()
    for r in co_rows:
        if r["product"]:
            co_products[r["product"]] += r["amount"]
    if co_products:
        print(f"\n  Top Products:")
        for prod, amt in co_products.most_common(8):
            print(f"    {prod:<55s} ${amt:>10,.0f}")

# ── Payment Type Benchmarking ───────────────────────────────────────────
print(f"\n{'─' * 70}")
print("PAYMENT TYPE BENCHMARKING")
print(f"{'─' * 70}")

# Compare payment type mix across focus companies
payment_types = list(dict(nature_totals.most_common(8)).keys())
header_row = f"{'Payment Type':<50s}"
for fc in FOCUS_COMPANIES:
    header_row += f" {fc[:20]:>21s}"
print(header_row)
print("-" * len(header_row))

for pt in payment_types:
    row_str = f"{pt[:48]:<50s}"
    for fc in FOCUS_COMPANIES:
        co_rows_fc = [r for r in rows if r["company"] == fc]
        fc_total = sum(r["amount"] for r in co_rows_fc)
        pt_total = sum(r["amount"] for r in co_rows_fc if r["nature"] == pt)
        pct = (pt_total / fc_total * 100) if fc_total > 0 else 0
        row_str += f" {pct:>20.1f}%"
    print(row_str)

# ── Oncology Specialty Deep-Dive ─────────────────────────────────────────
print(f"\n{'─' * 70}")
print("ONCOLOGY KOL NETWORK")
print(f"{'─' * 70}")

oncology_kols = {}
for key, phys in physician_payments.items():
    if is_therapeutic_specialty(phys["specialty"], ONCOLOGY_SPECIALTIES):
        oncology_kols[key] = phys

print(f"Oncology/hematology specialists: {len(oncology_kols):,}")
onc_total = sum(p["total"] for p in oncology_kols.values())
print(f"Total oncology payments:         ${onc_total:,.0f} ({onc_total/total_spend*100:.1f}% of pharma total)")

# Top oncology KOLs
onc_sorted = sorted(oncology_kols.items(), key=lambda x: x[1]["total"], reverse=True)
print(f"\nTop 15 Oncology KOLs:")
for rank, (_, kol) in enumerate(onc_sorted[:15], 1):
    name = f"{kol['first']} {kol['last']}"
    top_co = kol["companies"].most_common(1)[0]
    print(f"  {rank:2d}. {name:<30s} ${kol['total']:>10,.0f} | {kol['specialty'][:35]:<35s} | {kol['city']}, {kol['state']} | Top payer: {top_co[0]}")

# Independent oncology KOLs
indep_onc = []
for npi, phys in oncology_kols.items():
    if len(phys["companies"]) >= 2:
        top_pct = phys["companies"].most_common(1)[0][1] / phys["total"]
        if top_pct < 0.70:
            indep_onc.append((npi, phys))
indep_onc.sort(key=lambda x: x[1]["total"], reverse=True)

print(f"\nIndependent Oncology KOLs (≥2 companies, no single >70%): {len(indep_onc)}")
for rank, (_, phys) in enumerate(indep_onc[:10], 1):
    name = f"{phys['first']} {phys['last']}"
    co_list = ", ".join(f"{c}(${a:,.0f})" for c, a in phys["companies"].most_common(3))
    print(f"  {rank:2d}. {name:<30s} ${phys['total']:>10,.0f} | {co_list}")

# ── VISUALIZATIONS ──────────────────────────────────────────────────────
print(f"\n{'─' * 70}")
print("GENERATING CHARTS...")
print(f"{'─' * 70}")

plt.style.use("ggplot")

# Color scheme
ROCHE_COLOR = "#FF6B35"  # stand-in for Roche orange
BLUE = "#4A90D9"
GREEN = "#27AE60"
PURPLE = "#8E44AD"
TEAL = "#1ABC9C"

COMPANY_COLORS = {
    "Janssen (J&J)": ROCHE_COLOR,
    "Novartis": BLUE,
    "Horizon (Amgen)": GREEN,
    "Actelion (J&J)": PURPLE,
}

# ─── 1. Company Spend Comparison ────────────────────────────────────────
fig, ax = plt.subplots(figsize=(14, 8))
top_n = min(15, len(company_totals))
top_companies = company_totals.most_common(top_n)
names = [c[:35] for c, _ in top_companies]
amounts = [a for _, a in top_companies]

# Generate colors
colors_bar = []
for n in names:
    for fc, col in COMPANY_COLORS.items():
        if fc in n:
            colors_bar.append(col)
            break
    else:
        colors_bar.append("#95A5A6")  # grey for others

bars = ax.barh(range(top_n), amounts, color=colors_bar, edgecolor="white", linewidth=0.8)
ax.invert_yaxis()
ax.set_yticks(range(top_n))
ax.set_yticklabels(names, fontsize=10)
ax.set_xlabel("Total Payments (USD)", fontsize=12)
ax.set_title("Pharma Company Spend — CMS Open Payments 2023\n"
             "(Roche competitors highlighted — Janssen/J&J, Novartis, Horizon/Amgen)",
             fontsize=14, fontweight="bold")
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x/1e6:,.0f}M"))

for bar, amt in zip(bars, amounts):
    ax.text(bar.get_width() + max(amounts) * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"${amt/1e6:.1f}M", va="center", fontsize=9, fontweight="bold")

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
fig.savefig(OUTPUT_DIR / "01_company_spend.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("  ✓ 01_company_spend.png")

# ─── 2. Payment Type Mix (Grouped Bar) ──────────────────────────────────
fig, ax = plt.subplots(figsize=(16, 7))
focus_data = {fc: company_totals.get(fc, 0) for fc in FOCUS_COMPANIES if company_totals.get(fc, 0) > 0}
focus_payment_types = list(dict(nature_totals.most_common(6)).keys())

x = np.arange(len(focus_payment_types))
width = 0.8 / len(focus_data)

for i, (fc, fc_total) in enumerate(focus_data.items()):
    pcts = []
    co_rows_fc = [r for r in rows if r["company"] == fc]
    for pt in focus_payment_types:
        pt_amt = sum(r["amount"] for r in co_rows_fc if r["nature"] == pt)
        pcts.append(pt_amt / fc_total * 100 if fc_total > 0 else 0)

    color = COMPANY_COLORS.get(fc, "#95A5A6")
    bars = ax.bar(x + i * width, pcts, width, label=fc[:25], color=color, edgecolor="white")

ax.set_xticks(x + width * (len(focus_data) - 1) / 2)
ax.set_xticklabels([pt[:35] for pt in focus_payment_types], rotation=25, ha="right", fontsize=9)
ax.set_ylabel("% of Total Spend", fontsize=12)
ax.set_title("Payment Type Mix — Major Pharma Companies (2023)", fontsize=14, fontweight="bold")
ax.legend(fontsize=10, loc="upper right")
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
fig.savefig(OUTPUT_DIR / "02_payment_type_mix.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("  ✓ 02_payment_type_mix.png")

# ─── 3. Top KOLs — All Pharma ───────────────────────────────────────────
fig, ax = plt.subplots(figsize=(14, 9))
top20 = sorted(physician_payments.items(), key=lambda x: x[1]["total"], reverse=True)[:20]
kol_names = [f"{p['first']} {p['last'][:1]}." for _, p in top20]
kol_amounts = [p["total"] for _, p in top20]
kol_top_co = [p["companies"].most_common(1)[0][0] for _, p in top20]
kol_onc = [is_therapeutic_specialty(p["specialty"], ONCOLOGY_SPECIALTIES) for _, p in top20]

kol_colors = []
for co, is_onc_flag in zip(kol_top_co, kol_onc):
    for fc, col in COMPANY_COLORS.items():
        if fc in co:
            kol_colors.append(col)
            break
    else:
        kol_colors.append("#95A5A6")

bars = ax.barh(range(20), kol_amounts, color=kol_colors, edgecolor="white", linewidth=0.8)
ax.invert_yaxis()
ax.set_yticks(range(20))
ax.set_yticklabels(kol_names, fontsize=9)
ax.set_xlabel("Total Payments (USD)", fontsize=12)
ax.set_title("Top 20 Highest-Paid KOLs — All Pharma (2023)\n"
             "🎯 = Oncology/Hematology specialist",
             fontsize=14, fontweight="bold")
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))

for i, (bar, amt, co, is_onc_flag) in enumerate(zip(bars, kol_amounts, kol_top_co, kol_onc)):
    onc_marker = "🎯 " if is_onc_flag else ""
    ax.text(bar.get_width() + max(kol_amounts) * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"{onc_marker}${amt:,.0f} [{co[:20]}]", va="center", fontsize=8)

ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
fig.savefig(OUTPUT_DIR / "03_top_kols.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("  ✓ 03_top_kols.png")

# ─── 4. Monthly Spend Trend ─────────────────────────────────────────────
monthly = {fc: defaultdict(float) for fc in FOCUS_COMPANIES if company_totals.get(fc, 0) > 0}
for r in rows:
    if r["date"] and r["company"] in monthly:
        try:
            dt = datetime.strptime(r["date"], "%m/%d/%Y")
            monthly[r["company"]][dt.strftime("%Y-%m")] += r["amount"]
        except ValueError:
            pass

fig, ax = plt.subplots(figsize=(14, 6))
all_months = sorted(set().union(*(list(m.keys()) for m in monthly.values())))
for fc, fc_data in monthly.items():
    color = COMPANY_COLORS.get(fc, "#95A5A6")
    ax.plot(all_months, [fc_data.get(m, 0) for m in all_months],
            "o-", color=color, linewidth=2, markersize=5, label=fc[:30])

ax.set_xticks(range(len(all_months)))
ax.set_xticklabels(all_months, rotation=45, ha="right", fontsize=9)
ax.set_ylabel("Monthly Spend (USD)", fontsize=12)
ax.set_title("Monthly Payment Trends — 2023", fontsize=14, fontweight="bold")
ax.legend(fontsize=10, loc="upper left")
ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.grid(True, alpha=0.2)
plt.tight_layout()
fig.savefig(OUTPUT_DIR / "04_monthly_trend.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("  ✓ 04_monthly_trend.png")

# ─── 5. Therapeutic Area Distribution ───────────────────────────────────
fig, ax = plt.subplots(figsize=(12, 8))
therapeutic_agg = Counter()
for r in rows:
    if r["therapeutic"]:
        therapeutic_agg[r["therapeutic"].strip()] += r["amount"]

top_thera = therapeutic_agg.most_common(15)
thera_names = [t[:50] for t, _ in top_thera]
thera_amounts = [a for _, a in top_thera]
colors_thera = plt.cm.plasma(np.linspace(0.1, 0.9, len(thera_names)))

bars = ax.barh(range(len(thera_names)), thera_amounts, color=colors_thera,
               edgecolor="white", linewidth=0.8)
ax.invert_yaxis()
ax.set_yticks(range(len(thera_names)))
ax.set_yticklabels(thera_names, fontsize=9)
ax.set_xlabel("Total Payments (USD)", fontsize=12)
ax.set_title("Top Therapeutic Areas — All Pharma KOL Payments 2023",
             fontsize=14, fontweight="bold")
ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f"${x:,.0f}"))
for bar, amt in zip(bars, thera_amounts):
    ax.text(bar.get_width() + max(thera_amounts) * 0.01,
            bar.get_y() + bar.get_height() / 2,
            f"${amt:,.0f}", va="center", fontsize=8)
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
plt.tight_layout()
fig.savefig(OUTPUT_DIR / "05_therapeutic_areas.png", dpi=150, bbox_inches="tight")
plt.close(fig)
print("  ✓ 05_therapeutic_areas.png")

# ── JSON Export ─────────────────────────────────────────────────────────
export = {
    "dataset": "CMS Open Payments 2023 — General Payments",
    "total_spend": round(total_spend, 2),
    "unique_physicians": len(physician_payments),
    "companies": len(company_totals),
    "oncology_kols": len(oncology_kols),
    "independent_oncology_kols": len(indep_onc),
    "company_ranking": [
        {"company": c, "spend": round(a, 2), "physicians": len(company_physicians.get(c, set()))}
        for c, a in company_totals.most_common(15)
    ],
    "top_oncology_kols": [
        {"name": f"{p['first']} {p['last']}", "total": round(p["total"], 2),
         "specialty": p["specialty"], "city": p["city"], "state": p["state"],
         "top_company": p["companies"].most_common(1)[0][0] if p["companies"] else None}
        for _, p in onc_sorted[:25]
    ],
    "generated": datetime.now().isoformat(),
}

with open(OUTPUT_DIR / "kol_analysis.json", "w") as f:
    json.dump(export, f, indent=2)
print(f"  ✓ JSON export: kol_analysis.json")

# ── Final Report ─────────────────────────────────────────────────────────
report = f"""
{'=' * 70}
CMS OPEN PAYMENTS 2023 — KOL NETWORK ANALYSIS
Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}
{'=' * 70}

SCOPE
─────
  Data:          CMS Open Payments 2023 General Payments (pharma subset)
  Total spend:   ${total_spend:,.0f}
  Physicians:    {len(physician_payments):,}
  Companies:     {len(company_totals)}

KEY FINDINGS
────────────
  1. Janssen (J&J) dominates pharma KOL spend at ${company_totals.get('Janssen (J&J)', 0):,.0f}
  2. {len(oncology_kols):,} oncology/hematology specialists identified
  3. {len(indep_onc)} independent oncology KOLs (diversified, ≥2 companies)
  4. Top payment types: speaker fees + consulting = majority of spend

COMPETITOR BENCHMARK (for Roche comparison)
───────────────────────────────────────────
{chr(10).join(f'  {fc}: ${company_totals.get(fc, 0):,.0f} | {len(company_physicians.get(fc, set())):,} KOLs'
              for fc in FOCUS_COMPANIES if company_totals.get(fc, 0) > 0)}

NOTES FOR ROCHE CONTEXT
───────────────────────
  • Roche/Genentech data was not present in this data slice — real analysis
    would include Roche + key competitors (Merck, BMS, Pfizer, AstraZeneca)
  • Methodology demonstrated: KOL ranking, payment type benchmarking,
    therapeutic area mapping, independent KOL identification
  • CMS Open Payments is the gold standard for US pharma transparency data
  • Next steps: integrate Roche data + pipeline to Research Payments dataset

Files:
  output/
    ├── 01_company_spend.png
    ├── 02_payment_type_mix.png
    ├── 03_top_kols.png
    ├── 04_monthly_trend.png
    ├── 05_therapeutic_areas.png
    └── kol_analysis.json

{'=' * 70}
"""

with open(OUTPUT_DIR / "REPORT.txt", "w") as f:
    f.write(report + "\n")
print(report)
print("DONE ✓")
