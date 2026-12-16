-- Promo-abuse signal: the same courier and customer pair repeating very short,
-- promo-funded orders within a month. Real customers rarely get the same courier twice.
WITH pairs AS (
    SELECT
        city,
        order_month                                   AS month,
        courier_id,
        customer_id,
        COUNT(*)                                      AS orders,
        ROUND(AVG(distance_km), 2)                    AS avg_distance_km,
        ROUND(AVG(customer_promo_pkr > 0), 2)         AS promo_share,
        ROUND(AVG(actual_min - promised_min), 1)      AS avg_minutes_vs_promise,
        SUM(customer_promo_pkr + courier_incentive_pkr) AS incentives_paid_pkr
    FROM v_orders
    WHERE status = 'delivered'
    GROUP BY city, order_month, courier_id, customer_id
)
SELECT *
FROM pairs
WHERE orders >= 3
  AND avg_distance_km < 1.0
  AND promo_share >= 0.5
ORDER BY incentives_paid_pkr DESC;
