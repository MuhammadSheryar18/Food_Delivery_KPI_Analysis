"""
Courier peak-bonus A/B test (Lahore and Karachi, 29 Apr - 26 May 2026).

Question: does paying couriers PKR 40 per peak-hour delivery add enough
deliveries to pay for itself?

Method
- Unit of randomisation: courier. Outcome: peak deliveries per active day.
- Sample ratio mismatch (SRM) check on group sizes.
- Welch t-test, then CUPED using each courier's pre-period (1-28 Apr) as the
  covariate, which removes between-courier noise and tightens the interval.
- Guardrail: late-delivery rate (two-proportion z-test).
- Economics: bonus cost per incremental delivery vs contribution margin per order.
"""
import sqlite3
from contextlib import closing

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

from config import DB_PATH, FIG_DIR, TABLE_DIR

CM_QUERY = """
SELECT SUM(contribution_margin_pkr) * 1.0 / SUM(is_completed) AS cm_per_order
FROM v_orders
WHERE city IN ('Lahore', 'Karachi')
  AND order_date BETWEEN '2026-04-01' AND '2026-04-28'
"""


def load():
    with closing(sqlite3.connect(DB_PATH)) as con:
        activity = pd.read_sql_query("SELECT * FROM courier_experiment", con)
        cm_per_order = float(pd.read_sql_query(CM_QUERY, con)["cm_per_order"].iloc[0])
    return activity, cm_per_order


def courier_level(activity: pd.DataFrame) -> pd.DataFrame:
    """One row per courier with pre and experiment metrics side by side."""
    g = (activity
         .groupby(["courier_id", "city", "experiment_group", "period"])
         .agg(active_days=("activity_date", "count"),
              peak_deliveries=("peak_deliveries", "sum"),
              late_deliveries=("late_deliveries", "sum"),
              bonus=("bonus_paid_pkr", "sum"))
         .reset_index())
    g["deliveries_per_day"] = g["peak_deliveries"] / g["active_days"]
    wide = g.pivot_table(index=["courier_id", "city", "experiment_group"], columns="period",
                         values=["active_days", "peak_deliveries", "late_deliveries",
                                 "bonus", "deliveries_per_day"])
    wide.columns = [f"{metric}_{period}" for metric, period in wide.columns]
    return wide.dropna().reset_index()  # keep couriers active in both periods


def welch(treat: pd.Series, control: pd.Series):
    diff = treat.mean() - control.mean()
    se = np.sqrt(treat.var(ddof=1) / len(treat) + control.var(ddof=1) / len(control))
    p_value = stats.ttest_ind(treat, control, equal_var=False).pvalue
    return diff, se, p_value


def two_proportion_z(x1, n1, x2, n2):
    p1, p2 = x1 / n1, x2 / n2
    pooled = (x1 + x2) / (n1 + n2)
    se = np.sqrt(pooled * (1 - pooled) * (1 / n1 + 1 / n2))
    z = (p1 - p2) / se
    return p1, p2, 2 * stats.norm.sf(abs(z))


def run_ab_test() -> dict:
    activity, cm_per_order = load()
    df = courier_level(activity)
    is_treat = df["experiment_group"] == "treatment"

    counts = [int(is_treat.sum()), int((~is_treat).sum())]
    srm_p = stats.chisquare(counts).pvalue

    y = df["deliveries_per_day_experiment"]
    x = df["deliveries_per_day_pre"]
    theta = np.cov(x, y, ddof=1)[0, 1] / x.var(ddof=1)
    df["y_cuped"] = y - theta * (x - x.mean())

    raw_diff, raw_se, raw_p = welch(y[is_treat], y[~is_treat])
    cuped_diff, cuped_se, cuped_p = welch(df.loc[is_treat, "y_cuped"], df.loc[~is_treat, "y_cuped"])
    control_mean = y[~is_treat].mean()

    late_t, late_c, late_p = two_proportion_z(
        df.loc[is_treat, "late_deliveries_experiment"].sum(),
        df.loc[is_treat, "peak_deliveries_experiment"].sum(),
        df.loc[~is_treat, "late_deliveries_experiment"].sum(),
        df.loc[~is_treat, "peak_deliveries_experiment"].sum())

    treat_days = df.loc[is_treat, "active_days_experiment"].sum()
    treat_deliveries = df.loc[is_treat, "peak_deliveries_experiment"].sum()
    incremental = cuped_diff * treat_days
    bonus_cost = df.loc[is_treat, "bonus_experiment"].sum()
    cost_per_incremental = bonus_cost / incremental if incremental > 0 else float("inf")
    breakeven_bonus = cm_per_order * incremental / treat_deliveries

    result = {
        "couriers_treatment": counts[0],
        "couriers_control": counts[1],
        "srm_p_value": srm_p,
        "control_mean_deliveries_per_day": control_mean,
        "raw_lift_abs": raw_diff,
        "raw_ci_low": raw_diff - 1.96 * raw_se,
        "raw_ci_high": raw_diff + 1.96 * raw_se,
        "raw_p_value": raw_p,
        "cuped_theta": theta,
        "cuped_lift_abs": cuped_diff,
        "cuped_lift_pct": cuped_diff / control_mean,
        "cuped_ci_low": cuped_diff - 1.96 * cuped_se,
        "cuped_ci_high": cuped_diff + 1.96 * cuped_se,
        "cuped_p_value": cuped_p,
        "variance_reduction": 1 - (cuped_se / raw_se) ** 2,
        "late_rate_treatment": late_t,
        "late_rate_control": late_c,
        "late_rate_p_value": late_p,
        "incremental_deliveries": incremental,
        "bonus_cost_pkr": bonus_cost,
        "cost_per_incremental_delivery_pkr": cost_per_incremental,
        "cm_per_order_pkr": cm_per_order,
        "breakeven_bonus_per_delivery_pkr": breakeven_bonus,
    }
    pd.DataFrame([result]).T.rename(columns={0: "value"}).to_csv(
        TABLE_DIR / "ab_test_results.csv", index_label="metric")
    plot(df, is_treat)
    return result


def plot(df: pd.DataFrame, is_treat: pd.Series) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    for i, (label, mask) in enumerate([("Control", ~is_treat), ("Treatment", is_treat)]):
        for j, period in enumerate(["pre", "experiment"]):
            values = df.loc[mask, f"deliveries_per_day_{period}"]
            ci = 1.96 * values.std(ddof=1) / np.sqrt(len(values))
            ax.bar(j * 3 + i, values.mean(), yerr=ci, capsize=4,
                   color="#9aa5b1" if label == "Control" else "#2f6fde",
                   label=label if j == 0 else None)
    ax.set_xticks([0.5, 3.5], ["Pre-period (1-28 Apr)", "Experiment (29 Apr-26 May)"])
    ax.set_ylabel("Peak deliveries per courier per active day")
    ax.set_title("Peak bonus test: deliveries per courier (95% CI)")
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "ab_test_deliveries.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    for key, value in run_ab_test().items():
        print(f"{key}: {value:,.4f}")
