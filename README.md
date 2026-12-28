# After the delivery promise

**How much does the timing of a review change what we learn about late orders?** An analysis of 89,852 Brazilian e-commerce deliveries using DuckDB, Python and scikit-learn.

Among late orders with ratings, **71.6% of responses came before the recorded delivery**. A team tracking customer experience should separate feedback during the wait from feedback after receipt.

[**Open the live dashboard ↗**](https://feyzieskar.github.io/olist-delivery/) · [Download offline HTML](https://raw.githubusercontent.com/feyzieskar/olist-delivery/main/docs/index.html) · [Analysis code](analyze.py) · [SQL model](orders.sql) · [Result tables](results/)

The web dashboard runs directly in a browser on macOS, Windows and mobile. It uses the same aggregate inputs as the Power BI report. No sign-in or installation is required.

[Overview](https://feyzieskar.github.io/olist-delivery/#overview) · [Destinations](https://feyzieskar.github.io/olist-delivery/#states) · [Review timing](https://feyzieskar.github.io/olist-delivery/#reviews) · [Daily strategy](https://feyzieskar.github.io/olist-delivery/#strategy)

Select a year and destination to explore the first three tabs. The strategy tab has its own test month and daily capacity controls. [Read the research summary](https://feyzieskar.github.io/olist-delivery/brief.html).

[![Open the interactive delivery overview](docs/overview.png)](https://feyzieskar.github.io/olist-delivery/)

## Power BI report

[Explore four pages and download the Power BI project](powerbi/README.md) · [DAX and Power Query](powerbi/Olist.SemanticModel/definition/tables)

The report covers delivery trends, destination performance, survey timing and daily review capacity. It includes 27 DAX measures and embedded aggregate data. Open `powerbi/Olist.pbip` in Power BI Desktop on Windows and refresh. The design preview below was reconstructed from the report definitions. Desktop rendering remains unverified.

[![Power BI review timing design preview](powerbi/page-3.png)](powerbi/README.md)

## What the survey measures

Olist sends a survey when the order arrives or the estimated delivery date is due, according to the [data card](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). An unhappy customer can respond while still waiting. The answer timestamp lets us examine how strongly this matters.

| Response sample | On time, 1–2 stars | Late, 1–2 stars | Difference in percentage points (95% CI) |
|---|---:|---:|---:|
| All rated orders | 9.4% | 63.7% | 54.3 (53.1–55.5) |
| Answered at or after receipt | 9.4% | 20.1% | 10.7 (8.8–12.6) |
| Orders with a single response | 9.4% | 63.6% | 54.3 (53.0–55.5) |
| First rated purchase per buyer | 9.4% | 63.8% | 54.4 (53.2–55.6) |

The second row retains only 1,702 of 5,993 rated late orders. Customers who waited to answer may have different experiences. We cannot infer that the same customers would have changed their ratings after delivery. Intervals use an independent-order normal approximation for differences in proportions. They omit systematic selection and shared shocks across sellers or dates. [Sensitivity results](results/sensitivity.csv)

**Does the promise still matter for equally long waits?** Within each purchase quarter and exact delivery duration in calendar days, I required at least ten ratings in each group. I weighted both groups by the late-order counts across the same 87 cells. Low ratings were 58.5% for late orders versus 18.0% for on-time orders. Coverage was only 58.7% of rated late orders. Geography, product mix and survey timing can still differ. [Matched comparison](results/matched.csv)

## Where to investigate

- **Severity.** Low ratings rose from 26.6% at 1–2 days late to 57.3% at 3–5 days and 77.8% at 6–10 days. Test a status update before day three. These groups contain different orders and cannot establish an optimal contact time. [Delay bands](results/delay.csv)
- **Volume versus rate.** São Paulo had 1,532 delays across 37,235 deliveries (4.1%). Rio de Janeiro had nearly as many delays (1,453) on 11,587 deliveries (12.5%). Start a route and carrier audit in Rio. The data do not identify a responsible carrier. [Destination states](results/states.csv)
- **Time.** March 2018 peaked at 19.0% late, followed by 4.5% in April. Investigate promise rules and operating conditions before extrapolating one month to another. [Monthly series](results/months.csv)

## A daily review queue

Suppose an operations team can inspect about one in ten orders at the end of each purchase day. Can it find more future delays than a rule that checks the shortest promised windows first?

Training used 70,756 purchases through April 2018 delivered before June. May provided a buffer for outcomes to arrive. June and July supplied 12,252 held-out deliveries, including 279 delays (2.28%). Both policies rank the same orders each day, round capacity up and break ties by order ID.

| Daily budget | Orders checked | Model hits | Shortest-window hits | Model precision | Model recall |
|---:|---:|---:|---:|---:|---:|
| 5% | 643 | 45 | 29 | 7.0% | 16.1% |
| 10% | 1,255 | 65 | 43 | 5.2% | 23.3% |
| 20% | 2,477 | 111 | 67 | 4.5% | 39.8% |

At 10%, the model found **22 additional delays** at equal workload. It also produced 1,190 false alarms and missed 214 delays. Recall fell from 35.2% in June to 19.2% in July. Across the holdout, average precision was 0.060 versus 0.034 for the rule, with ROC AUC of 0.706 versus 0.637. [Monthly and overall backtest](results/backtest.csv)

The histogram gradient boosting model uses basket size, seller count, merchandise value, freight, promised days, weekday, origin and destination states and an interstate indicator. Multiple seller orders get a separate origin label and are grouped with non-local orders. These fields are assumed available at checkout. The archive cannot verify whether estimates were revised. The model excludes actual shipment events, delivery timestamps and review information from its inputs.

**Decision.** Pilot inexpensive internal tracking checks. Avoid automatic customer alerts based solely on this score. The backtest conditions on eventual delivery, which a live team cannot know. First shadow-score all incoming orders and record cancellations separately. Next, randomly assign eligible flagged orders to an internal check or usual handling. Compare late delivery rates, support contacts and cost per avoided delay. Collect a separate survey at a fixed interval after receipt in both groups.

## Data and reproducibility

[Olist's Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) contains 99,441 orders. The [audit](results/audit.csv) excludes 2,963 other statuses, 8 invalid or missing date records and 6,618 purchases outside January 2017 through July 2018. This window skips sparse launch months and leaves follow-up time near the archive boundary. Some censoring may remain.

- **Grain.** One row per order. SQL aggregates items with seller states and selects the latest review answer per order before joining orders and customers. A deterministic review ID breaks timestamp ties.
- **Delivery.** Late means received on a calendar date after the estimated date. Same-day arrivals count as on time. The 6,138 late orders represent 6.83% of completed deliveries in scope.
- **Ratings.** 89,230 orders have a score. Only those enter rating denominators. The remaining 622 stay in operational metrics. Merchandise totals use item prices in BRL and exclude freight.
- **Attribution.** Olist supplied the anonymized data under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). The filtered, joined and aggregated results and dashboard are shared under the same terms. Raw files are excluded from Git.

Use Python 3.12 and curl from the repository root.

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze.py
python -m unittest -v
```

The script downloads the public archive, verifies five CSV checksums, builds the order table in memory and regenerates the result tables and dashboard. If Kaggle requires sign-in, download the archive from the data card and extract the CSV files directly into `data/`. Run `python report.py` to rebuild just the page from published aggregates. The preview is a static browser screenshot.
