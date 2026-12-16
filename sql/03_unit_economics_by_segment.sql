-- Unit economics per completed order, H1 2026, by city and service type.
-- Sorted worst first: the top rows are where the business loses money.
SELECT
    city,
    service_type,
    SUM(is_completed)                                                      AS completed_orders,
    ROUND(1.0 * SUM(gmv_pkr) / SUM(is_completed), 1)                       AS avg_fare_pkr,
    ROUND(SUM(revenue_pkr) / SUM(is_completed), 2)                         AS revenue_per_order_pkr,
    ROUND(1.0 * SUM(courier_incentive_pkr) / SUM(is_completed), 2)        AS courier_incentive_per_order_pkr,
    ROUND(1.0 * SUM(customer_promo_pkr) / SUM(is_completed), 2)           AS promo_per_order_pkr,
    ROUND(SUM(payment_cost_pkr + support_cost_pkr) / SUM(is_completed), 2) AS other_costs_per_order_pkr,
    ROUND(SUM(contribution_margin_pkr) / SUM(is_completed), 2)            AS cm_per_order_pkr,
    ROUND(SUM(contribution_margin_pkr) / SUM(gmv_pkr), 4)                 AS cm_pct_of_gmv
FROM v_orders
WHERE order_date >= '2026-01-01'
GROUP BY city, service_type
ORDER BY cm_per_order_pkr;
