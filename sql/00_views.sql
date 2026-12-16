-- Order-level view with every metric the other queries need.
-- Cost assumptions (change them here):
--   card / wallet processing fee = 1.8% of fare
--   support cost per incident    = PKR 200
--   on time                      = delivered within promised time + 5 minutes
--   Perfect Delivery             = on time, no incident, and rating 4-5 or not rated
--   contribution margin (CM)     = revenue - courier incentives - customer promos
--                                  - payment fees - support costs

DROP VIEW IF EXISTS v_orders;

CREATE VIEW v_orders AS
SELECT
    b.*,
    b.revenue_pkr
      - b.courier_incentive_pkr
      - b.customer_promo_pkr
      - b.payment_cost_pkr
      - b.support_cost_pkr AS contribution_margin_pkr
FROM (
    SELECT
        o.*,
        substr(o.order_date, 1, 7) AS order_month,
        CASE WHEN o.status = 'delivered' THEN 1 ELSE 0 END AS is_completed,
        CASE WHEN o.status = 'delivered' THEN o.fare_pkr ELSE 0 END AS gmv_pkr,
        CASE WHEN o.status = 'delivered' THEN o.fare_pkr * o.commission_rate ELSE 0 END AS revenue_pkr,
        CASE WHEN o.status = 'delivered' AND o.payment_method IN ('card', 'wallet')
             THEN o.fare_pkr * 0.018 ELSE 0 END AS payment_cost_pkr,
        CASE WHEN o.incident_type IS NOT NULL THEN 200 ELSE 0 END AS support_cost_pkr,
        CASE WHEN o.status = 'delivered' AND o.actual_min <= o.promised_min + 5
             THEN 1 ELSE 0 END AS is_on_time,
        CASE WHEN o.status = 'delivered'
              AND o.actual_min <= o.promised_min + 5
              AND o.incident_type IS NULL
              AND (o.rating IS NULL OR o.rating >= 4)
             THEN 1 ELSE 0 END AS is_perfect_delivery
    FROM orders o
) b;
