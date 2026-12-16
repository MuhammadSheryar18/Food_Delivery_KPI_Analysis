"""Charts for the README and the monthly business review, built from outputs/tables/."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import FIG_DIR, TABLE_DIR

CITY_COLORS = {"Lahore": "#2f6fde", "Karachi": "#e4572e", "Islamabad": "#29a36a", "Faisalabad": "#9c6ade"}


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e4e7eb", lw=0.8)
    ax.set_axisbelow(True)


def monthly_trends():
    m = pd.read_csv(TABLE_DIR / "02_monthly_metrics_tree.csv")
    m = m[m["city"] != "All cities"].copy()
    m["month"] = pd.to_datetime(m["month"])
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2))
    panels = [("completed_orders", "Completed orders per month"),
              ("revenue_pkr", "Revenue per month (PKR)"),
              ("cm_per_order_pkr", "Contribution margin per order (PKR)")]
    for ax, (col, title) in zip(axes, panels):
        for city, color in CITY_COLORS.items():
            d = m[m["city"] == city]
            ax.plot(d["month"], d[col], color=color, lw=1.8, label=city)
        ax.set_title(title, loc="left")
        _style(ax)
    axes[2].axhline(0, color="#1f2933", lw=1)
    axes[0].legend(frameon=False)
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "monthly_trends.png", dpi=150)
    plt.close(fig)


def revenue_anomalies():
    daily = pd.read_csv(TABLE_DIR / "01_daily_kpis.csv", parse_dates=["order_date"])
    flags = pd.read_csv(TABLE_DIR / "04_revenue_anomalies.csv", parse_dates=["order_date"])
    fig, axes = plt.subplots(2, 2, figsize=(14, 7), sharex=True)
    for ax, (city, color) in zip(axes.flat, CITY_COLORS.items()):
        d = daily[daily["city"] == city]
        ax.plot(d["order_date"], d["revenue_pkr"], color=color, lw=0.9)
        f = flags[(flags["city"] == city) & ~flags["likely_driver"].str.startswith("Expected")]
        ax.scatter(f["order_date"], f["revenue_pkr"], color="#1f2933", s=22, zorder=3,
                   label="Flagged drop (>30% and >3 SD below baseline)")
        ax.set_title(f"{city}: daily revenue (PKR)", loc="left")
        _style(ax)
    axes.flat[0].legend(frameon=False, loc="upper left")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(FIG_DIR / "revenue_anomalies.png", dpi=150)
    plt.close(fig)


def budget_vs_actual():
    b = pd.read_csv(TABLE_DIR / "07_budget_vs_actual.csv")
    h1 = b.groupby("city")[["completed_orders", "budget_completed_orders",
                            "revenue_pkr", "budget_revenue_pkr"]].sum()
    h1["orders_variance"] = h1["completed_orders"] / h1["budget_completed_orders"] - 1
    h1["revenue_variance"] = h1["revenue_pkr"] / h1["budget_revenue_pkr"] - 1
    h1 = h1.reindex(list(CITY_COLORS))
    fig, ax = plt.subplots(figsize=(8, 4))
    x = range(len(h1))
    ax.bar([i - 0.2 for i in x], h1["orders_variance"] * 100, width=0.4, color="#9aa5b1", label="Completed orders")
    ax.bar([i + 0.2 for i in x], h1["revenue_variance"] * 100, width=0.4, color="#2f6fde", label="Revenue")
    ax.axhline(0, color="#1f2933", lw=1)
    ax.set_xticks(list(x), h1.index)
    ax.set_ylabel("H1 2026 actual vs budget (%)")
    ax.set_title("H1 2026: actual vs budget by city", loc="left")
    ax.legend(frameon=False)
    _style(ax)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "budget_vs_actual.png", dpi=150)
    plt.close(fig)


def make_charts():
    monthly_trends()
    revenue_anomalies()
    budget_vs_actual()


if __name__ == "__main__":
    make_charts()
