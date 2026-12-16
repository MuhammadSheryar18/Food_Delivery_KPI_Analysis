-- Daily KPIs by city: the base table for the dashboard and anomaly checks.
SELECT
    order_date,
    city,
    COUNT(*)                                                      AS orders_created,
    SUM(is_completed)                                             AS completed_orders,
    ROUND(1.0 - AVG(is_completed), 4)                             AS cancellation_rate,
    SUM(gmv_pkr)                                                  AS gmv_pkr,
    ROUND(SUM(revenue_pkr))                                       AS revenue_pkr,
    ROUND(SUM(revenue_pkr) / NULLIF(SUM(gmv_pkr), 0), 4)          AS take_rate,
    SUM(courier_incentive_pkr + customer_promo_pkr)               AS incentive_spend_pkr,
    ROUND(SUM(contribution_margin_pkr))                           AS contribution_margin_pkr,
    ROUND(1.0 * SUM(is_perfect_delivery) / NULLIF(SUM(is_completed), 0), 4) AS perfect_delivery_rate
FROM v_orders
GROUP BY order_date, city
ORDER BY order_date, city;
