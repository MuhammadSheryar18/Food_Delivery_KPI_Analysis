# Food Delivery KPI Analysis: profitable growth for a courier marketplace

An end-to-end analytics project for an on-demand delivery business in four Pakistani cities
(Lahore, Karachi, Islamabad, Faisalabad), January 2025 to June 2026.

It answers the questions a delivery business unit faces every month:

1. **Is the business growing profitably?** A metrics tree from orders to contribution margin, by city.
2. **Where do we lose money per order?** Unit economics by city and service type.
3. **Why did revenue drop?** Automatic detection of revenue drops, split into volume and take-rate drivers.
4. **Is anyone gaming our incentives?** Promo-abuse detection from courier–customer patterns.
5. **Is service quality holding?** Perfect Delivery and incident-rate guardrails.
6. **Are we on budget, and what comes next?** Budget vs actual, and a Q3 2026 order and revenue forecast.
7. **Should we roll out a courier peak bonus?** A/B test with CUPED, a guardrail, and ROI.

**Tools:** SQL (SQLite: CTEs, window functions, views), Python (pandas, SciPy, statsmodels), matplotlib, Power BI.

## Results

Full output: [`outputs/summary.md`](outputs/summary.md). All figures in PKR.

| Question | Finding |
|---|---|
| Growth | June 2026: 15,362 completed orders (+51.6% vs June 2025) and revenue of 444,754 (+51.7%). H1 2026 take rate 10.65%, contribution margin 7.58 per order. |
| Unit economics | Islamabad's promo push turned its CM per order from +10.59 (Sep 2025) to −0.43 (Nov 2025). Weakest H1 2026 segments: Islamabad Merchant B2B (−5.39 per order) and Faisalabad Food & Grocery (−4.02). |
| Revenue drops | Found the Karachi outage (10–12 Sep 2025, revenue down up to 59%, volume driver) and the Lahore commission bug (16–21 Jan 2026, down 41–48%, take-rate driver). |
| Promo abuse | 72 suspicious courier–customer pairs in Faisalabad: 12 couriers, 36 customers, about 128,000 in incentives paid. |
| Service quality | Faisalabad and Karachi breach the Perfect Delivery guardrail (72%) in 17 and 18 of 18 months. |
| Budget | H1 2026 revenue below budget in every city: Lahore −6.3%, Karachi −5.9%, Islamabad −4.7%, Faisalabad −0.5% (orders +2.3%). |
| Forecast | Backtest error (MAPE) 4.4% on Apr–Jun 2026. Q3 2026 forecast: 50,000 completed orders and 1.45 million revenue. |
| Peak-bonus test | +8.8% peak deliveries per courier (95% CI +6.5% to +11.2%, p < 0.001). CUPED cut variance by 88%; without it the test was not significant (p = 0.34). Late rate rose from 11.0% to 13.0%. Each extra delivery cost 470 in bonus against 11.59 of CM. **Recommendation: do not roll out.** |

![Monthly trends](outputs/figures/monthly_trends.png)
![Revenue anomalies](outputs/figures/revenue_anomalies.png)
![A/B test](outputs/figures/ab_test_deliveries.png)
![Forecast](outputs/figures/forecast.png)
![Budget vs actual](outputs/figures/budget_vs_actual.png)

## Metrics tree

```mermaid
flowchart LR
    CM[Contribution margin] --> REV[Revenue]
    CM --> INC[Incentive spend]
    CM --> VAR[Other variable costs]
    REV --> GMV[GMV]
    REV --> TR[Take rate]
    GMV --> CO[Completed orders]
    GMV --> FARE[Average fare]
    CO --> OC[Orders created]
    CO --> COMP[Completion rate]
    COMP --> SUP[Courier supply]
    INC --> CI[Courier incentives]
    INC --> PR[Customer promos]
    VAR --> PAY[Payment fees]
    VAR --> SUPP[Support cost of incidents]
```

| Metric | Definition |
|---|---|
| GMV | Sum of fares of completed orders |
| Take rate | Revenue / GMV (commission: Food 12%, Parcel C2C 10%, Merchant B2B 8%) |
| Contribution margin (CM) | Revenue − courier incentives − customer promos − payment fees (1.8% of card/wallet fares) − support cost (PKR 200 per incident) |
| On time | Delivered within the promised time + 5 minutes |
| Perfect Delivery | On time, no incident, and rated 4–5 or not rated |
| Guardrails | Perfect Delivery ≥ 72%, incident rate ≤ 2% |

## Data

The data is **simulated** by [`src/generate_data.py`](src/generate_data.py). No public dataset contains
commissions, courier incentives, a budget and an experiment together, so I built a realistic simulation
with weekly and hourly demand patterns, Ramadan and Eid effects, and city-level growth.

To practise the investigations an analyst does in this role, the simulation contains five business events
that the analysis must find without being told where they are:

| Event | Where it shows up |
|---|---|
| Karachi dispatch outage, Sep 2025 | `04_revenue_anomalies` |
| Lahore commission configuration bug, Jan 2026 | `04_revenue_anomalies` (take-rate driver) |
| Faisalabad promo-abuse ring, Feb–Mar 2026 | `05_fraud_signals` |
| Islamabad promo push from Oct 2025 | `02_monthly_metrics_tree`, `03_unit_economics_by_segment` |
| Courier peak-bonus A/B test, May 2026 | `src/ab_test.py` |

| Table | Rows (approx.) | Grain |
|---|---|---|
| `orders` | ~230,000 | One order |
| `budget` | 24 | Month × city, 2026 |
| `courier_experiment` | ~31,000 | Courier × day, Apr–May 2026 |

## Project structure

```
├── src/
│   ├── generate_data.py      # simulate orders, budget, experiment
│   ├── build_db.py           # load CSVs to SQLite, run every sql/ file
│   ├── ab_test.py            # SRM check, Welch t-test, CUPED, guardrail, ROI
│   ├── forecast.py           # Holt-Winters backtest and Q3 2026 forecast
│   ├── report_charts.py      # charts for this README
│   ├── summary.py            # writes outputs/summary.md
│   └── run_all.py            # runs everything in order
├── sql/
│   ├── 00_views.sql                     # order-level metrics view (v_orders)
│   ├── 01_daily_kpis.sql
│   ├── 02_monthly_metrics_tree.sql      # monthly business review table
│   ├── 03_unit_economics_by_segment.sql
│   ├── 04_revenue_anomalies.sql         # same-weekday baseline, driver split
│   ├── 05_fraud_signals.sql
│   ├── 06_service_quality_guardrails.sql
│   ├── 07_budget_vs_actual.sql
│   └── 08_ab_test_summary.sql
└── outputs/
    ├── tables/     # every query result as CSV (feeds Power BI)
    ├── figures/
    └── summary.md
```

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python src/run_all.py
```

The run takes about a minute. Use `python src/run_all.py --regenerate` to rebuild the data.

## Method notes

- **Revenue anomalies:** each day is compared with the same weekday over the previous eight weeks.
  A day is flagged when revenue is at least 30% below that baseline and more than 3 standard
  deviations below it (a simpler 20% rule flagged 152 days, mostly noise). Each flag is classified:
  if the take rate fell more than 5%, the cause is pricing or commission; if completed orders fell
  more than 15%, it is volume. Eid days are labelled as expected.
- **Promo abuse:** real customers rarely get the same courier three times in a month. Repeated
  courier–customer pairs with very short trips and mostly promo-funded orders are flagged.
- **A/B test:** randomised by courier. CUPED uses each courier's pre-period deliveries to remove
  between-courier noise. The late-delivery rate is a guardrail. ROI compares bonus cost per
  incremental delivery with contribution margin per order. This treats every extra delivery as
  fully incremental to the platform, so it is an upper bound on value.
- **Forecast:** Holt-Winters on log orders with a linear trend and weekly seasonality, trained on
  cleaned data (flagged fraud removed, Eid days interpolated). Backtested on Apr–Jun 2026 before
  forecasting Jul–Sep 2026. A damped trend on raw orders under-forecast by 10.5%; modelling growth
  on the log scale brought the error to 4.4%.

## Power BI dashboard

Load the CSVs in `outputs/tables/` into Power BI:

- **Page 1, Overview:** KPI cards (completed orders, GMV, revenue, take rate, CM per order) and monthly trends from `02_monthly_metrics_tree`.
- **Page 2, Unit economics:** a matrix of city × service type from `03_unit_economics_by_segment`.
- **Page 3, Quality and risk:** guardrail table from `06`, anomalies from `04`, fraud pairs from `05`.
- **Page 4, Plan:** budget vs actual from `07` and the forecast from `forecast_q3_2026`.

## Author

Muhammad Sheryar: [LinkedIn](https://www.linkedin.com/in/muhammad-sheryar-8342ab1b0/)
