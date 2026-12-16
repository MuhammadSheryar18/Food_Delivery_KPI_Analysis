-- Monthly business review table: every level of the metrics tree, by city and in total.
-- CM = completed orders x avg fare x take rate - incentives - other variable costs
WITH monthly AS (
    SELECT
        order_month AS month,
        city,
        COUNT(*)                                                    AS orders_created,
        SUM(is_completed)                                           AS completed_orders,
        COUNT(DISTINCT CASE WHEN is_completed = 1 THEN courier_id END) AS active_couriers,
        SUM(gmv_pkr)                                                AS gmv_pkr,
        SUM(revenue_pkr)                                            AS revenue_pkr,
        SUM(courier_incentive_pkr)                                  AS courier_incentives_pkr,
        SUM(customer_promo_pkr)                                     AS customer_promos_pkr,
        SUM(payment_cost_pkr + support_cost_pkr)                    AS other_variable_costs_pkr,
        SUM(contribution_margin_pkr)                                AS contribution_margin_pkr
    FROM v_orders
    GROUP BY order_month, city

    UNION ALL

    SELECT
        order_month,
        'All cities',
        COUNT(*),
        SUM(is_completed),
        COUNT(DISTINCT CASE WHEN is_completed = 1 THEN courier_id END),
        SUM(gmv_pkr),
        SUM(revenue_pkr),
        SUM(courier_incentive_pkr),
        SUM(customer_promo_pkr),
        SUM(payment_cost_pkr + support_cost_pkr),
        SUM(contribution_margin_pkr)
    FROM v_orders
    GROUP BY order_month
)
SELECT
    month,
    city,
    orders_created,
    completed_orders,
    ROUND(1.0 * completed_orders / orders_created, 4)                          AS completion_rate,
    active_couriers,
    ROUND(1.0 * completed_orders / active_couriers, 1)                         AS orders_per_active_courier,
    gmv_pkr,
    ROUND(1.0 * gmv_pkr / completed_orders, 1)                                 AS avg_fare_pkr,
    ROUND(revenue_pkr)                                                         AS revenue_pkr,
    ROUND(revenue_pkr / gmv_pkr, 4)                                            AS take_rate,
    courier_incentives_pkr,
    customer_promos_pkr,
    ROUND(1.0 * (courier_incentives_pkr + customer_promos_pkr) / gmv_pkr, 4)   AS incentive_pct_of_gmv,
    ROUND(other_variable_costs_pkr)                                            AS other_variable_costs_pkr,
    ROUND(contribution_margin_pkr)                                             AS contribution_margin_pkr,
    ROUND(contribution_margin_pkr / completed_orders, 2)                       AS cm_per_order_pkr,
    ROUND(contribution_margin_pkr / gmv_pkr, 4)                                AS cm_pct_of_gmv
FROM monthly
ORDER BY month, city;
