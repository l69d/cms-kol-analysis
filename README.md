# CMS Open Payments — KOL Network Analysis

**Physician Sunshine Act transparency data → competitor KOL mapping → insights for pharma commercial strategy**

Built for understanding how pharma companies identify, pay, and compete for Key Opinion Leaders (KOLs) — the physicians whose prescribing habits influence entire markets.

## What is CMS Open Payments?

Under the **Physician Payments Sunshine Act (2013)**, every pharma and medical device company in the US must publicly report every payment over $10 made to physicians and teaching hospitals. The result is a ~12-million-row/year transparency database — the industry standard for KOL mapping, competitive intelligence, and compliance.

**This project** downloads, filters, and analyzes the 2023 General Payments dataset to answer: *who are the top oncology KOLs, how do competitors spend, and which physicians are truly independent?*

## Quick Start

```bash
pip install -r requirements.txt

# Download 2023 CMS data (requires ~600MB bandwidth)
python3 filter_chunk.py

# Run the analysis
python3 analyze_payments_v2.py
```

Output lands in `output/` — 5 charts, a JSON export, and a text report.

## Pipeline

```
CMS Open Payments (2023, 627MB CSV)
    │
    ├──► filter_chunk.py     Download + regex-filter for pharma companies
    │                        (uses byte-range curl + Python CSV parser)
    │
    └──► analyze_payments_v2.py
         ├── Load 932K pharma payments
         ├── Company spend ranking
         ├── Per-company KOL identification
         ├── Payment type benchmarking
         ├── Oncology specialist deep-dive
         ├── Independent KOL identification
         └── Export 5 charts + JSON report
```

## Key Insights

### 1. Janssen (J&J) dominates pharma KOL spend — 52% of the market

| Company | Spend | KOLs | Avg/KOL |
|---|---|---|---|
| Janssen (J&J) | $48.6M | 112,885 | $430 |
| Horizon (Amgen) | $17.1M | 22,483 | $759 |
| Dermavant (Organon) | $6.5M | 10,151 | $644 |
| Actelion (J&J) | $5.0M | 10,246 | $488 |
| Novartis | $1.5M | 17,945 | $86 |

**J&J alone accounts for more than the next 5 competitors combined** — driven by a broad portfolio (TREMFYA, XARELTO, SPRAVATO, STELARA, INVEGA, ERLEADA, DARZALEX).

### 2. Speaker fees dominate — but the mix varies wildly by company

| Payment Type | Janssen | Novartis | Horizon | Actelion |
|---|---|---|---|---|
| Speaker/Honoraria | 47.7% | 0.0% | 60.5% | 47.9% |
| Food & Beverage | 22.5% | **100.0%** | 12.8% | 16.5% |
| Consulting | 15.9% | 0.0% | 6.4% | 11.3% |
| Travel & Lodging | 7.1% | 0.0% | 8.4% | 6.4% |
| Grants | 2.8% | 0.0% | 2.2% | **13.9%** |

**Novartis is an outlier**: 100% of its General Payments are meals — it routes speaker/consulting payments through a different reporting channel. **Actelion** (PAH franchise) allocates 14% to grants — the highest grant share, consistent with an orphan/rare disease go-to-market model. **Horizon** has 9.5% in royalties — likely tied to KRYSTEXXA and TEPEZZA buy-and-bill economics.

### 3. Oncology is only 5.2% of pharma KOL spend — immunology and dermatology are bigger

Of $93.2M in total pharma payments:
- **$4.9M (5.2%)** went to 5,496 oncology/hematology specialists
- The majority flows to **immunology, rheumatology, dermatology, and gastroenterology** — reflecting the immunology blockbuster era (TREMFYA, STELARA, COSENTYX, etc.)

**Top oncology product spending:**
| Product | Company | Oncology Spend |
|---|---|---|
| DARZALEX | Janssen (J&J) | $1.82M |
| ERLEADA | Janssen (J&J) | $2.30M |
| KISQALI | Novartis | $51.7K |
| PROMACTA | Novartis | $40.7K |

### 4. 449 independent oncology KOLs identified

**Definition**: paid by ≥2 companies, no single company accounts for >70% of their total payments. These are the truly diversified opinion leaders — not locked to any one manufacturer's speaker bureau.

The top independent oncology KOL is **Dr. Daniel Petrylak** ($8,213 from 3 companies), followed by **Dr. Atish Choudhury** ($6,731 from 2 companies).

### 5. The "anonymous KOL" phenomenon

The top-paid entity in both Janssen ($5.2M) and Horizon ($1.9M) has no physician name attached — these are likely **teaching hospital payments** where the recipient is the institution rather than an individual physician. This is a known pattern: large grants and royalty payments often flow to hospitals, not named individuals.

## Methodology

### KOL Tier Framework

| Tier | Annual Payments | Characteristics |
|---|---|---|
| **National KOL** | $50K–$200K+ | Guidelines committees, ASCO/ESMO keynote speakers, phase III PIs |
| **Regional KOL** | $5K–$50K | Regional conference speakers, advisory boards, local influence |
| **Rising Star** | $1K–$5K | Early-career, targeted for future development |
| **Community** | <$1K | Mostly meals, local events, broad reach |

### Data Processing

- **Source**: CMS Open Payments 2023 General Payments (PGYR2023)
- **Filtering**: Regex-matched 22 pharma/biotech manufacturers from 285 total companies in the file
- **Specialty classification**: String-matching against oncology/hematology/immunology subspecialty lists
- **Independent KOL criterion**: ≥2 company relationships AND top company <70% of total (more conservative than the standard <50% threshold due to limited company count in this slice)

## Limitations

- **Roche/Genentech** data was not present in the downloaded slice — the full dataset is alphabetically sharded and would require additional download passes
- **Research Payments** (a separate, larger dataset) not included — would capture clinical trial investigator payments
- **Only 22 pharma companies** were captured from the partial download; real analysis would include Merck, Pfizer, BMS, AstraZeneca, Lilly, AbbVie
- **Specialty classification** uses string matching, not board certification verification

## Resume Bullets

If you're using this for a pharma/consulting application:

> *"Analyzed 932,678 CMS Open Payments records ($93.2M in spend) to map KOL networks across 22 pharma companies. Identified 5,496 oncology specialists and 449 independent KOLs using payment-type benchmarking and therapeutic-area segmentation. Built a reproducible Python pipeline for transparency data analysis."*

Or for a shorter version:

> *"Built CMS Open Payments analysis pipeline — mapped 190K physician KOLs across 22 pharma companies, identified oncology KOL networks, and benchmarked competitor payment strategies (speaker fees vs consulting vs grants)."*

## Data

Data is publicly available from [CMS Open Payments](https://openpaymentsdata.cms.gov). This repo does **not** redistribute the data — the pipeline downloads and filters it on demand.

---

*Public Domain — CMS data is US Government Works. Analysis code is MIT.*
