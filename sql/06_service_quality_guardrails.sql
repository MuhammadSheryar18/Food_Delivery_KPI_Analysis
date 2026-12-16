-- Monthly service quality by city, checked against guardrails:
--   Perfect Delivery rate must stay at or above 72%
--   incident rate must stay at or below 2%
WITH m AS (
    SELECT
        order_month                                                   AS month,
        city,
        COUNT(*)                                                      AS orders_created,
        SUM(is_completed)                                             AS completed_orders,
        SUM(is_on_time)                                               AS on_time,
        SUM(is_perfect_delivery)                                      AS perfect,
        SUM(CASE WHEN incident_type IS NOT NULL THEN 1 ELSE 0 END)    AS incidents,
        SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END)         AS cancels,
        SUM(CASE WHEN cancel_reason = 'no_courier' THEN 1 ELSE 0 END) AS no_courier_cancels,
        AVG(rating)                                                   AS avg_rating
    FROM v_orders
    GROUP BY order_month, city
)
SELECT
    month,
    city,
    completed_orders,
    ROUND(1.0 * on_time / completed_orders, 4)            AS on_time_rate,
    ROUND(1.0 * perfect / completed_orders, 4)            AS perfect_delivery_rate,
    ROUND(1.0 * incidents / completed_orders, 4)          AS incident_rate,
    ROUND(1.0 * cancels / orders_created, 4)              AS cancellation_rate,
    ROUND(1.0 * no_courier_cancels / orders_created, 4)   AS no_courier_cancel_rate,
    ROUND(avg_rating, 2)                                  AS avg_rating,
    CASE
        WHEN 1.0 * perfect / completed_orders < 0.72   THEN 'Breach: Perfect Delivery below 72%'
        WHEN 1.0 * incidents / completed_orders > 0.02 THEN 'Breach: incident rate above 2%'
        ELSE 'OK'
    END AS guardrail_status
FROM m
ORDER BY month, city;
