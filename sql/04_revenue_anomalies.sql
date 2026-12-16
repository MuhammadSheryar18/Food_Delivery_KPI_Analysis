-- Days where a city's revenue fell at least 30% AND more than 3 standard deviations
-- below its baseline (both, so small-city noise is not flagged).
-- Baseline = mean and spread of the same weekday over the previous 8 weeks.
-- (z < -3 is tested as: squared gap > 9 x variance, so no SQRT function is needed.)
-- The drop is then split into its driver: fewer orders, or a lower take rate.
WITH holidays(holiday_date) AS (
    VALUES ('2025-03-31'), ('2025-04-01'), ('2025-04-02'),
           ('2025-06-07'), ('2025-06-08'), ('2025-06-09'),
           ('2026-03-20'), ('2026-03-21'), ('2026-03-22'),
           ('2026-05-27'), ('2026-05-28'), ('2026-05-29')
),
daily AS (
    SELECT
        order_date,
        city,
        CAST(strftime('%w', order_date) AS INTEGER)       AS weekday,
        SUM(is_completed)                                 AS completed_orders,
        SUM(revenue_pkr)                                  AS revenue_pkr,
        SUM(revenue_pkr) / NULLIF(SUM(gmv_pkr), 0)        AS take_rate
    FROM v_orders
    GROUP BY order_date, city
),
baseline AS (
    SELECT
        d.*,
        AVG(completed_orders)          OVER w AS base_orders,
        AVG(revenue_pkr)               OVER w AS base_revenue,
        AVG(revenue_pkr * revenue_pkr) OVER w AS base_revenue_sq,
        AVG(take_rate)                 OVER w AS base_take_rate,
        COUNT(*)                       OVER w AS base_weeks
    FROM daily d
    WINDOW w AS (PARTITION BY city, weekday ORDER BY order_date
                 ROWS BETWEEN 8 PRECEDING AND 1 PRECEDING)
)
SELECT
    b.order_date,
    b.city,
    b.completed_orders,
    ROUND(b.base_orders, 1)                          AS baseline_orders,
    ROUND(b.revenue_pkr)                             AS revenue_pkr,
    ROUND(b.base_revenue)                            AS baseline_revenue_pkr,
    ROUND(b.revenue_pkr / b.base_revenue - 1, 3)     AS revenue_vs_baseline,
    ROUND(b.completed_orders / b.base_orders - 1, 3) AS orders_vs_baseline,
    ROUND(b.take_rate / b.base_take_rate - 1, 3)     AS take_rate_vs_baseline,
    CASE
        WHEN h.holiday_date IS NOT NULL                     THEN 'Expected: Eid holiday'
        WHEN b.take_rate / b.base_take_rate - 1 < -0.05     THEN 'Take-rate drop: check pricing / commission config'
        WHEN b.completed_orders / b.base_orders - 1 < -0.15 THEN 'Volume drop: check outages, supply, demand'
        ELSE 'Mixed: check fares and service mix'
    END AS likely_driver
FROM baseline b
LEFT JOIN holidays h ON h.holiday_date = b.order_date
WHERE b.base_weeks = 8
  AND b.revenue_pkr < 0.70 * b.base_revenue
  AND (b.revenue_pkr - b.base_revenue) * (b.revenue_pkr - b.base_revenue)
      > 9 * (b.base_revenue_sq - b.base_revenue * b.base_revenue)
ORDER BY b.order_date, b.city;
