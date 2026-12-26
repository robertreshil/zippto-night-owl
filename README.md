# Zippto Night Owl: are late-night orders making or losing money?

**India AI Open · Round 2 · Data Analyst (Gen AI) · Build**

Zippto launched midnight–4 AM delivery in 4 cities 8 weeks ago, with free
delivery for a random half of users. The CFO thinks nights burn cash; Growth
says they build a habit. This project settles it with data.

## Verdict

- **Night orders lose Rs 21.52 per order** (29,343 orders since launch,
  -Rs 6.32 lakh total). Day orders make **Rs 97.17 per order**.
- The loss is a fixed-cost density problem: margin before store cost is
  similar everywhere (Rs 47.68–49.65/order), but Hyderabad (-Rs 52.14/order)
  and Gurugram (-Rs 50.65) spread the same 4-store night cost over half of
  Bengaluru's volume (Bengaluru: -Rs 1.77/order, near break-even).
- **Free delivery lifted night orders +14.85%** per assigned user
  (0.7467 vs 0.6501), but conversion was flat (21.53% vs 21.18%), the lift
  faded from +36.6% in week 1 to ~0% in week 8, and margin per assigned
  user fell (Rs 27.82 vs Rs 40.30 before store cost).
- Night habit is real (85.72% of night customers ordered 2+ times) but
  there is no daytime halo: night and non-night users order in the day at
  the same rate.

## What's here

| File | What it is |
|---|---|
| `report.pdf` | Full report: CFO memo (M6), data quality (M1), unit economics (M2), 12 answers (M3), experiment (M4), dashboard + bonus (M5), AI judgment (M7) |
| `docs/index.html` | Live dashboard (static, no login; GitHub Pages) with city / hour-band / week / experiment filters, drill-down and ask-the-data |
| `docs/report.pdf` | Same report, served next to the dashboard |
| `answers.md` / `answers.csv` | The 12 business questions with answers |
| `queries.sql` | Cleaning SQL + one query per question (Q1–Q12) |
| `analysis.py` | Reproducible analysis: cleans raw data, answers all questions, experiment readout, bonus analyses, dashboard aggregates |
| `build_dashboard.py`, `make_report.py` | Regenerate the dashboard and report from `data/summary.json` |
| `data/` | Aggregated outputs only (summary, weekly, hourly, dashboard cube) |

## Definitions

- **Night** = placed 00:00–04:00 IST. **Since launch** = on/after
  28 Sep 2026 00:00 IST.
- Cleaned data: delivered orders only; 3,702 duplicate rows and 900 test
  orders removed; 13 city spellings mapped to 4 cities; 102,224 UTC
  timestamps converted to IST.
- Refunds are negative rows linked by `order_id` minus `-R` and classified
  by the **base** order (refund timestamps are base time + 6 hours).
- Margin: net revenue = 22% × (GMV − discount) + delivery fee, minus rider
  cost by hour, Rs 7 packaging, and night store cost
  (16 stores × Rs 2,300 × 56 nights = Rs 20,60,800).

## Reproduce

The raw dataset is not committed. Download it from the brief, extract it,
then:

```bash
pip install pandas numpy scipy matplotlib
python3 analysis.py --data-dir /path/to/extracted_dataset
python3 build_dashboard.py
python3 make_report.py
```

## Headline answers

316,981 cleaned delivered orders · night share since launch 16.89% ·
AOV night Rs 475.08 vs day Rs 575.30 · on-time night 80.31% (15-min
promise) vs day 66.58% (10-min promise) · refund rate night 2.72% vs day
1.81% of GMV · worst night city Hyderabad. Full table in `answers.md`.
