-- Zippto Night Owl: cleaning + the 12 business questions
-- Dialect: DuckDB / PostgreSQL-style SQL. Table `orders_raw` is orders.csv
-- loaded as-is; `experiment_assignment` and `stores` are the dimension CSVs.
-- Definitions: night = 00:00-04:00 IST; since launch = >= 2026-09-28 00:00 IST.
-- Refunds are negative rows whose order_id is the base order_id + '-R';
-- they are classified by the BASE order (city, night/day, launch period),
-- never by the refund row's own timestamp (which is base time + 6 hours).

-- ============================ CLEANING ============================
CREATE OR REPLACE VIEW orders_clean AS
WITH typed AS (
    SELECT *,
        CASE lower(trim(city))
            WHEN 'mumbai' THEN 'Mumbai' WHEN 'bombay' THEN 'Mumbai'
            WHEN 'bengaluru' THEN 'Bengaluru' WHEN 'bangalore' THEN 'Bengaluru'
            WHEN 'blr' THEN 'Bengaluru'
            WHEN 'gurugram' THEN 'Gurugram' WHEN 'gurgaon' THEN 'Gurugram'
            WHEN 'hyderabad' THEN 'Hyderabad' WHEN 'hyd' THEN 'Hyderabad'
        END AS city_clean,
        CASE WHEN created_at LIKE '%Z'                       -- legacy_pos = UTC
             THEN CAST(replace(created_at, 'Z', '') AS TIMESTAMP)
                  + INTERVAL 5 HOUR + INTERVAL 30 MINUTE     -- UTC -> IST
             ELSE CAST(created_at AS TIMESTAMP) END          -- app = IST
        AS ts_ist,
        ROW_NUMBER() OVER (PARTITION BY order_id
                           ORDER BY CASE source_system WHEN 'app' THEN 0 ELSE 1 END)
            AS rn                                            -- keep app copy
    FROM orders_raw
)
SELECT * EXCLUDE (rn),
       extract(hour FROM ts_ist) < 4 AS is_night,
       ts_ist >= TIMESTAMP '2026-09-28 00:00:00' AS since_launch
FROM typed
WHERE rn = 1                 -- drop 3,702 duplicate rows
  AND is_test = false;       -- drop 900 unique test orders

CREATE OR REPLACE VIEW delivered AS
SELECT * FROM orders_clean WHERE status = 'DELIVERED';

CREATE OR REPLACE VIEW refunds_linked AS
SELECT r.*, -r.gmv AS refund_amt,
       d.city_clean AS base_city, d.is_night AS base_night,
       d.since_launch AS base_since_launch
FROM orders_clean r
JOIN delivered d ON d.order_id = replace(r.order_id, '-R', '')
WHERE r.status = 'REFUNDED';

-- Margin per delivered order (before night store cost)
CREATE OR REPLACE VIEW delivered_margin AS
SELECT d.*,
       0.22 * (d.gmv - d.discount) + d.delivery_fee AS net_revenue,
       CASE WHEN extract(hour FROM d.ts_ist) BETWEEN 0 AND 3 THEN 58
            WHEN extract(hour FROM d.ts_ist) IN (4, 5, 22, 23) THEN 42
            ELSE 34 END AS rider_cost,
       0.22 * (d.gmv - d.discount) + d.delivery_fee
         - CASE WHEN extract(hour FROM d.ts_ist) BETWEEN 0 AND 3 THEN 58
                WHEN extract(hour FROM d.ts_ist) IN (4, 5, 22, 23) THEN 42
                ELSE 34 END
         - 7 AS margin_before_store          -- Rs7 packaging
FROM delivered d;

-- Night store cost: 16 night-enabled stores x Rs2,300 x 56 nights
-- (28 Sep-22 Nov 2026) = Rs2,060,800, incl. store-nights with no orders.
-- Per city: 4 stores x Rs2,300 x 56 = Rs515,200.

-- ============================ Q1 ============================
-- Delivered orders after cleaning, all 16 weeks  -> 316,981
SELECT count(*) AS delivered_orders FROM delivered;

-- ============================ Q2 ============================
-- Net GMV (GMV - linked refunds) by city since launch, ranked
SELECT d.city_clean,
       sum(d.gmv) - coalesce(sum(r.refund_amt), 0) AS net_gmv
FROM delivered d
LEFT JOIN (SELECT base_city, sum(refund_amt) AS refund_amt
           FROM refunds_linked WHERE base_since_launch
           GROUP BY base_city) r ON r.base_city = d.city_clean
WHERE d.since_launch
GROUP BY d.city_clean
ORDER BY net_gmv DESC;
-- Bengaluru 32,123,771.74 | Mumbai 29,164,027.49
-- Gurugram 17,017,372.66  | Hyderabad 16,815,852.52

-- ============================ Q3 ============================
-- Night share of orders since launch  -> 16.89% (29,343 / 173,726)
SELECT 100.0 * sum(CASE WHEN is_night THEN 1 ELSE 0 END) / count(*) AS night_share_pct,
       sum(CASE WHEN is_night THEN 1 ELSE 0 END) AS night_orders,
       count(*) AS total_orders
FROM delivered WHERE since_launch;

-- ============================ Q4 ============================
-- AOV (GMV) night vs day since launch  -> Night 475.08, Day 575.30
SELECT is_night, avg(gmv) AS aov, count(*) AS orders
FROM delivered WHERE since_launch GROUP BY is_night;

-- ============================ Q5 ============================
-- On-time % night vs day since launch  -> Night 80.31%, Day 66.58%
-- (night promise is 15 min, day promise is 10 min: not like-for-like)
SELECT is_night,
       100.0 * avg(CASE WHEN delivered_minutes <= promised_minutes
                        THEN 1.0 ELSE 0 END) AS ontime_pct,
       avg(promised_minutes) AS promised, avg(delivered_minutes) AS actual
FROM delivered WHERE since_launch GROUP BY is_night;

-- ============================ Q6 ============================
-- Contribution margin/order night vs day since launch
-- Night: (sum(margin_before_store) - 2,060,800) / 29,343 = -21.52
-- Day:    sum(margin_before_store) / 144,383              = +97.17
SELECT is_night, count(*) AS orders,
       avg(margin_before_store) AS margin_before_store_per_order,
       (sum(margin_before_store)
        - CASE WHEN is_night THEN 2060800 ELSE 0 END) / count(*)
           AS margin_per_order
FROM delivered_margin WHERE since_launch GROUP BY is_night;

-- ============================ Q7 ============================
-- Most negative night margin/order by city  -> Hyderabad (-52.14)
SELECT city_clean, count(*) AS night_orders,
       (sum(margin_before_store) - 515200) / count(*) AS margin_per_order
FROM delivered_margin
WHERE since_launch AND is_night
GROUP BY city_clean ORDER BY margin_per_order;
-- Hyderabad -52.14 | Gurugram -50.65 | Mumbai -9.41 | Bengaluru -1.77

-- ============================ Q8 ============================
-- Night repeat rate  -> 85.72% (7,687 / 8,968 customers with 2+)
WITH per_customer AS (
    SELECT customer_id, count(*) AS night_orders
    FROM delivered WHERE since_launch AND is_night GROUP BY customer_id)
SELECT 100.0 * avg(CASE WHEN night_orders >= 2 THEN 1.0 ELSE 0 END)
           AS repeat_pct,
       sum(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS customers_2plus,
       count(*) AS night_customers
FROM per_customer;

-- ============================ Q9 ============================
-- Refund rate (refunded GMV / GMV) by BASE order night/day since launch
-- Night 2.72%, Day 1.81%
SELECT d.is_night,
       100.0 * coalesce(sum(r.refund_amt), 0) / sum(d.gmv) AS refund_rate_pct
FROM (SELECT is_night, sum(gmv) AS gmv FROM delivered
      WHERE since_launch GROUP BY is_night) d
LEFT JOIN (SELECT base_night, sum(refund_amt) AS refund_amt
           FROM refunds_linked WHERE base_since_launch
           GROUP BY base_night) r ON r.base_night = d.is_night
GROUP BY d.is_night, d.gmv, r.refund_amt;

-- ============================ Q10 ============================
-- Duplicate order rows removed  -> 3,702
SELECT count(*) - count(DISTINCT order_id) AS duplicate_rows_removed
FROM orders_raw;

-- ============================ Q11 ============================
-- Raw rows with UTC timestamps  -> 102,224 (all legacy_pos, 'Z' suffix)
SELECT count(*) AS utc_rows FROM orders_raw WHERE created_at LIKE '%Z';

-- ============================ Q12 ============================
-- Experiment: night orders per ASSIGNED user (zeros included) + lift
-- Free delivery 0.7467, Control 0.6501, Lift +14.85%
WITH per_user AS (
    SELECT e.customer_id, e.experiment_group,
           count(d.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN delivered d
      ON d.customer_id = e.customer_id AND d.since_launch AND d.is_night
    GROUP BY e.customer_id, e.experiment_group)
SELECT experiment_group, count(*) AS assigned_users,
       sum(night_orders) AS night_orders,
       avg(night_orders) AS night_orders_per_assigned_user
FROM per_user GROUP BY experiment_group;
-- lift = 100 * (0.7467 / 0.6501 - 1) = +14.85%
