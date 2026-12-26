# Zippto Night Owl — answer table (M3)

Definitions: night = 00:00–04:00 IST; since launch = on/after 28 Sep 2026 00:00 IST; cleaned delivered orders only; refunds classified by the base order. Each query is in `queries.sql` under the matching Q number; `analysis.py` recomputes the same answers from the raw CSVs.

| Q | Question | Answer | Query |
|---|---|---|---|
| 1 | Delivered orders after cleaning (16 weeks) | **316,981** | `queries.sql` Q1 |
| 2 | Net GMV by city since launch, ranked | **1. Bengaluru Rs 32,123,771.74; 2. Mumbai Rs 29,164,027.49; 3. Gurugram Rs 17,017,372.66; 4. Hyderabad Rs 16,815,852.52** | `queries.sql` Q2 |
| 3 | Night share of orders since launch | **16.89% (29,343/173,726)** | `queries.sql` Q3 |
| 4 | AOV night / day since launch | **Night Rs 475.08; Day Rs 575.30** | `queries.sql` Q4 |
| 5 | On-time % night / day since launch | **Night 80.31%; Day 66.58%** | `queries.sql` Q5 |
| 6 | Contribution margin/order night / day since launch | **Night Rs -21.52; Day Rs 97.17** | `queries.sql` Q6 |
| 7 | City with most negative night margin/order | **Hyderabad (Rs -52.14/order)** | `queries.sql` Q7 |
| 8 | Night repeat rate (2+ night orders) | **85.72% (7,687/8,968)** | `queries.sql` Q8 |
| 9 | Refund rate night / day since launch | **Night 2.72%; Day 1.81%** | `queries.sql` Q9 |
| 10 | Duplicate order rows removed | **3,702** | `queries.sql` Q10 |
| 11 | Raw rows with UTC timestamps | **102,224** | `queries.sql` Q11 |
| 12 | Experiment night orders/assigned user + lift | **Free delivery 0.7467; Control 0.6501; Lift +14.85%** | `queries.sql` Q12 |

Notes: Q5 on-time is not like-for-like (night promise 15 min, day promise 10 min). Q6 includes night store cost of Rs 20,60,800 (16 stores × Rs 2,300 × 56 nights). Q12 divides by all assigned users, including zero-order users.
