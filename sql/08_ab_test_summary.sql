-- Courier peak-bonus experiment: descriptive summary by period and group.
-- The statistical test (Welch t-test with CUPED) is in src/ab_test.py.
SELECT
    period,
    experiment_group,
    COUNT(DISTINCT courier_id)                              AS couriers,
    COUNT(*)                                                AS courier_days,
    ROUND(AVG(peak_online_hours), 2)                        AS avg_peak_online_hours,
    ROUND(AVG(peak_deliveries), 2)                          AS peak_deliveries_per_courier_day,
    ROUND(1.0 * SUM(late_deliveries) / SUM(peak_deliveries), 4) AS late_rate,
    SUM(bonus_paid_pkr)                                     AS bonus_paid_pkr
FROM courier_experiment
GROUP BY period, experiment_group
ORDER BY period DESC, experiment_group;
