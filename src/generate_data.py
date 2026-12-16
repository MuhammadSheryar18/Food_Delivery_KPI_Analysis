"""
Simulate a delivery marketplace in four Pakistani cities, Jan 2025 - Jun 2026.

The data is synthetic (no public dataset has courier incentives, take rates and an
experiment together). Business events are planted on purpose so the analysis has
real problems to find:

  1. Karachi dispatch outage, 10-12 Sep 2025          -> order volume drop
  2. Lahore commission bug, 15-21 Jan 2026            -> C2C and B2B take rate = 0
  3. Faisalabad promo-abuse ring, 1 Feb - 15 Mar 2026  -> fake short promo orders
  4. Islamabad promo push from 1 Oct 2025             -> growth bought with discounts
  5. Courier peak-bonus A/B test, Lahore and Karachi, 29 Apr - 26 May 2026

Outputs (in data/): orders.csv, budget.csv, courier_experiment.csv
"""
import numpy as np
import pandas as pd

from config import DATA_DIR, ensure_dirs

SEED = 42
START = pd.Timestamp("2025-01-01")
END = pd.Timestamp("2026-06-30")

CITIES = {
    "Lahore": {"code": "LHR", "base": 120, "growth": 0.030, "couriers": 450, "delay": 0.0},
    "Karachi": {"code": "KHI", "base": 105, "growth": 0.025, "couriers": 400, "delay": 3.0},
    "Islamabad": {"code": "ISB", "base": 55, "growth": 0.035, "couriers": 190, "delay": -1.0},
    "Faisalabad": {"code": "FSD", "base": 35, "growth": 0.045, "couriers": 130, "delay": 1.5},
}
SERVICES = np.array(["Food & Grocery", "Parcel C2C", "Merchant B2B"])
SERVICE_MIX = [0.55, 0.25, 0.20]
COMMISSION = {"Food & Grocery": 0.12, "Parcel C2C": 0.10, "Merchant B2B": 0.08}

DOW_FACTOR = np.array([0.93, 0.90, 0.95, 1.00, 1.10, 1.12, 1.03])  # Mon..Sun
HOUR_WEIGHTS = np.array([0.5, 0.3, 0.2, 0.1, 0.1, 0.2, 0.5, 1.0, 1.5, 2.0, 2.5, 3.5,
                         5.0, 5.5, 4.0, 3.0, 3.0, 3.5, 4.5, 6.0, 6.5, 5.5, 3.5, 1.5])
HOUR_P = HOUR_WEIGHTS / HOUR_WEIGHTS.sum()
PEAK_HOURS = [12, 13, 14, 19, 20, 21, 22]

RAMADAN = [("2025-03-01", "2025-03-30"), ("2026-02-18", "2026-03-19")]
EID = [("2025-03-31", "2025-04-02"), ("2025-06-07", "2025-06-09"),
       ("2026-03-20", "2026-03-22"), ("2026-05-27", "2026-05-29")]

BASE_PROMO_RATE = 0.04
ISB_PROMO_START = pd.Timestamp("2025-10-01")


def in_window(dates, start, end) -> np.ndarray:
    return np.asarray((dates >= pd.Timestamp(start)) & (dates <= pd.Timestamp(end)))


def calendar_factor(dates: pd.DatetimeIndex) -> np.ndarray:
    factor = np.ones(len(dates))
    for start, end in RAMADAN:
        factor[in_window(dates, start, end)] *= 0.94
    for start, end in EID:
        factor[in_window(dates, start, end)] *= 0.70
    return factor


def expected_daily_orders(city: str, cfg: dict, dates: pd.DatetimeIndex) -> np.ndarray:
    months = np.asarray((dates - START).days) / 30.44
    volume = cfg["base"] * (1 + cfg["growth"]) ** months
    volume = volume * DOW_FACTOR[np.asarray(dates.dayofweek)] * calendar_factor(dates)
    if city == "Islamabad":
        volume = volume * np.where(np.asarray(dates >= ISB_PROMO_START), 1.12, 1.0)
    return volume


def make_ids(prefix: str, numbers: np.ndarray, width: int) -> np.ndarray:
    return np.char.add(prefix, np.char.zfill(numbers.astype(str), width))


def simulate_city_orders(rng, city: str, cfg: dict, dates: pd.DatetimeIndex) -> pd.DataFrame:
    code = cfg["code"]
    expected = expected_daily_orders(city, cfg, dates)
    daily = rng.poisson(expected * rng.lognormal(0.0, 0.05, len(dates)))
    if city == "Karachi":  # planted event 1: dispatch outage
        outage = in_window(dates, "2025-09-10", "2025-09-12")
        daily = np.where(outage, np.round(daily * 0.55), daily).astype(int)

    n = int(daily.sum())
    day = np.repeat(dates.values, daily)
    hour = rng.choice(24, size=n, p=HOUR_P)
    created_at = (pd.to_datetime(day) + pd.to_timedelta(hour, unit="h")
                  + pd.to_timedelta(rng.integers(0, 3600, n), unit="s"))
    is_peak = np.isin(hour, PEAK_HOURS)

    service = SERVICES[rng.choice(3, size=n, p=SERVICE_MIX)]
    zone_no = rng.choice(np.arange(1, 7), size=n, p=[0.25, 0.20, 0.18, 0.15, 0.12, 0.10])
    distance = np.clip(rng.lognormal(np.log(3.5), 0.55, n), 0.5, 25).round(1)
    surge = np.where(is_peak, 1.15, 1.0) * rng.uniform(0.95, 1.05, n)
    fare = np.round((120 + 32 * distance) * surge).astype(int)

    commission = pd.Series(service).map(COMMISSION).to_numpy()
    if city == "Lahore":  # planted event 2: commission config bug
        bug_days = np.asarray((created_at >= pd.Timestamp("2026-01-15"))
                              & (created_at < pd.Timestamp("2026-01-22")))
        bug = bug_days & np.isin(service, ["Parcel C2C", "Merchant B2B"])
        commission = np.where(bug, 0.0, commission)

    payment = rng.choice(["cash", "card", "wallet"], size=n, p=[0.68, 0.22, 0.10])
    payment = np.where(service == "Merchant B2B", "invoice", payment)

    customer_pool = max(2000, n // 6)
    customer_id = make_ids(f"{code}-C", rng.integers(1, customer_pool + 1, n), 6)
    merchant_id = np.where(service == "Parcel C2C", None,
                           make_ids(f"{code}-M", rng.integers(1, 301, n), 4))
    courier_weights = rng.gamma(2.0, 1.0, cfg["couriers"])
    courier_weights /= courier_weights.sum()
    courier_no = rng.choice(cfg["couriers"], size=n, p=courier_weights) + 1
    courier_id = make_ids(f"{code}-K", courier_no, 4)

    promised = np.round(20 + 3.2 * distance).astype(int)
    delay = rng.normal(-3, 7, n) + np.where(is_peak, 4.0, 0.0) + cfg["delay"]
    actual = np.maximum(8, np.round(promised + delay))

    p_cancel = 0.05 + 0.03 * is_peak + (0.01 if city == "Karachi" else 0.0)
    cancelled = rng.random(n) < p_cancel
    delivered = ~cancelled
    reasons = np.array(["no_courier", "customer", "courier"])
    reason = np.where(is_peak,
                      reasons[rng.choice(3, n, p=[0.55, 0.30, 0.15])],
                      reasons[rng.choice(3, n, p=[0.30, 0.50, 0.20])])

    very_late = delivered & (actual > promised + 15)
    incident = delivered & (rng.random(n) < 0.012 + 0.006 * very_late)
    incident_types = np.array(["damaged", "lost", "wrong_item"])
    incident_type = np.where(incident, incident_types[rng.choice(3, n, p=[0.5, 0.2, 0.3])], None)

    bad_experience = (actual > promised + 5) | incident
    good_rating = rng.choice([5, 4, 3, 2, 1], n, p=[0.62, 0.25, 0.08, 0.03, 0.02])
    bad_rating = rng.choice([5, 4, 3, 2, 1], n, p=[0.25, 0.25, 0.20, 0.15, 0.15])
    rated = delivered & (rng.random(n) < 0.45)
    rating = np.where(rated, np.where(bad_experience, bad_rating, good_rating), np.nan)

    peak_bonus = np.where(is_peak & (rng.random(n) < 0.35), 30, 0)
    quest_bonus = np.where(rng.random(n) < 0.08, 50, 0)
    courier_incentive = np.where(delivered, peak_bonus + quest_bonus, 0)

    promo_rate = np.full(n, BASE_PROMO_RATE)
    if city == "Islamabad":  # planted event 4: promo push
        promo_rate = np.where(np.asarray(created_at >= ISB_PROMO_START), 0.15, promo_rate)
    customer_promo = np.where(delivered & (rng.random(n) < promo_rate), 100, 0)

    return pd.DataFrame({
        "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "order_date": created_at.strftime("%Y-%m-%d"),
        "city": city,
        "zone": [f"{city} Z{z}" for z in zone_no],
        "service_type": service,
        "customer_id": customer_id,
        "merchant_id": merchant_id,
        "courier_id": courier_id,
        "distance_km": distance,
        "is_peak": is_peak.astype(int),
        "fare_pkr": fare,
        "commission_rate": commission,
        "payment_method": payment,
        "status": np.where(cancelled, "cancelled", "delivered"),
        "cancel_reason": np.where(cancelled, reason, None),
        "promised_min": promised,
        "actual_min": np.where(delivered, actual, np.nan),
        "incident_type": incident_type,
        "rating": rating,
        "courier_incentive_pkr": courier_incentive,
        "customer_promo_pkr": customer_promo,
    })


def simulate_promo_abuse(rng) -> pd.DataFrame:
    """Planted event 3: 36 fake customers, each tied to one of 12 new couriers."""
    dates = pd.date_range("2026-02-01", "2026-03-15")
    daily = rng.poisson(15, len(dates))
    n = int(daily.sum())
    day = np.repeat(dates.values, daily)
    hour = rng.integers(10, 24, n)
    created_at = (pd.to_datetime(day) + pd.to_timedelta(hour, unit="h")
                  + pd.to_timedelta(rng.integers(0, 3600, n), unit="s"))
    customer_no = rng.integers(0, 36, n)
    distance = rng.uniform(0.3, 0.8, n).round(1)
    promised = np.round(20 + 3.2 * distance).astype(int)

    return pd.DataFrame({
        "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
        "order_date": created_at.strftime("%Y-%m-%d"),
        "city": "Faisalabad",
        "zone": "Faisalabad Z1",
        "service_type": "Food & Grocery",
        "customer_id": make_ids("FSD-C", customer_no + 900001, 6),
        "merchant_id": "FSD-M0007",
        "courier_id": make_ids("FSD-K", customer_no % 12 + 901, 4),
        "distance_km": distance,
        "is_peak": np.isin(hour, PEAK_HOURS).astype(int),
        "fare_pkr": np.round(120 + 32 * distance).astype(int),
        "commission_rate": 0.12,
        "payment_method": "cash",
        "status": "delivered",
        "cancel_reason": None,
        "promised_min": promised,
        "actual_min": (promised - rng.integers(6, 11, n)).astype(float),
        "incident_type": None,
        "rating": 5.0,
        "courier_incentive_pkr": 50,
        "customer_promo_pkr": 150,
    })


def build_budget() -> pd.DataFrame:
    """2026 plan: expected volume plus a 1.2% monthly stretch target."""
    dates = pd.date_range("2026-01-01", "2026-06-30")
    month_index = np.asarray(dates.month) - 1
    rows = []
    for city, cfg in CITIES.items():
        planned = expected_daily_orders(city, cfg, dates) * 1.012 ** (month_index + 1) * 0.93
        monthly = pd.Series(planned, index=dates.strftime("%Y-%m")).groupby(level=0).sum()
        for month, orders in monthly.items():
            orders = round(orders)
            rows.append({
                "month": month,
                "city": city,
                "budget_completed_orders": orders,
                "budget_gmv_pkr": round(orders * 265),
                "budget_revenue_pkr": round(orders * 265 * 0.11),
            })
    return pd.DataFrame(rows)


def simulate_courier_experiment(rng) -> pd.DataFrame:
    """Planted event 5: PKR 40 bonus per peak-hour delivery for treatment couriers."""
    periods = {
        "pre": pd.date_range("2026-04-01", "2026-04-28"),
        "experiment": pd.date_range("2026-04-29", "2026-05-26"),
    }
    frames = []
    for city in ["Lahore", "Karachi"]:
        cfg = CITIES[city]
        k = cfg["couriers"]
        courier_id = make_ids(f"{cfg['code']}-K", np.arange(1, k + 1), 4)
        treated = rng.random(k) < 0.5
        propensity = rng.gamma(4.0, 0.75, k)  # typical peak hours online per day
        active_prob = rng.uniform(0.4, 0.9, k)

        for period, days in periods.items():
            d = len(days)
            active = rng.random((k, d)) < active_prob[:, None]
            treat_now = treated[:, None] & (period == "experiment")
            hours = propensity[:, None] * rng.lognormal(0, 0.25, (k, d))
            hours = np.clip(hours * np.where(treat_now, 1.10, 1.0), 0.25, 7).round(2)
            deliveries = rng.poisson(hours * 1.6)
            late = rng.binomial(deliveries, np.where(treat_now, 0.13, 0.11))
            bonus = np.where(treat_now, deliveries * 40, 0)

            i, j = np.nonzero(active)
            frames.append(pd.DataFrame({
                "activity_date": days.strftime("%Y-%m-%d")[j],
                "courier_id": courier_id[i],
                "city": city,
                "experiment_group": np.where(treated[i], "treatment", "control"),
                "period": period,
                "peak_online_hours": hours[i, j],
                "peak_deliveries": deliveries[i, j],
                "late_deliveries": late[i, j],
                "bonus_paid_pkr": bonus[i, j],
            }))
    return pd.concat(frames, ignore_index=True)


def main() -> None:
    ensure_dirs()
    rng = np.random.default_rng(SEED)
    dates = pd.date_range(START, END)

    frames = [simulate_city_orders(rng, city, cfg, dates) for city, cfg in CITIES.items()]
    frames.append(simulate_promo_abuse(rng))
    orders = pd.concat(frames, ignore_index=True).sort_values("created_at", kind="stable")
    orders.insert(0, "order_id", [f"ORD{i:07d}" for i in range(1, len(orders) + 1)])

    budget = build_budget()
    experiment = simulate_courier_experiment(rng)

    orders.to_csv(DATA_DIR / "orders.csv", index=False)
    budget.to_csv(DATA_DIR / "budget.csv", index=False)
    experiment.to_csv(DATA_DIR / "courier_experiment.csv", index=False)
    print(f"orders: {len(orders):,} rows | budget: {len(budget)} rows | "
          f"courier_experiment: {len(experiment):,} rows")


if __name__ == "__main__":
    main()
