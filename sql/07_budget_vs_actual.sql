-- 2026 budget vs actual by month and city: completed orders and revenue.
WITH actual AS (
    SELECT
        order_month       AS month,
        city,
        SUM(is_completed) AS completed_orders,
        SUM(gmv_pkr)      AS gmv_pkr,
        SUM(revenue_pkr)  AS revenue_pkr
    FROM v_orders
    WHERE order_date >= '2026-01-01'
    GROUP BY order_month, city
)
SELECT
    b.month,
    b.city,
    a.completed_orders,
    b.budget_completed_orders,
    ROUND(1.0 * a.completed_orders / b.budget_completed_orders - 1, 4) AS orders_variance,
    ROUND(a.revenue_pkr)                                               AS revenue_pkr,
    b.budget_revenue_pkr,
    ROUND(a.revenue_pkr / b.budget_revenue_pkr - 1, 4)                 AS revenue_variance
FROM budget b
LEFT JOIN actual a
       ON a.month = b.month
      AND a.city = b.city
ORDER BY b.month, b.city;
