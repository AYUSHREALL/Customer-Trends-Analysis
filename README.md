# Customer Purchase Trends Analysis

A classroom team project extended in this fork with reproducible data checks, SQL analysis, regression tests, and findings verified against the bundled dataset.

**Maintained by Ayush Kumar.** The original classroom README credited **Madhav**; that attribution is retained here. The original notebook, PostgreSQL query file, and Power BI report remain available alongside the extensions.

## Business questions

- How do subscribed and nonsubscribed customers compare on recorded purchase value?
- How many frequent buyers are not subscribed, and could they be an audience for a subscription experiment?
- Which products rank highest within each category?
- How does revenue vary by purchase history, payment method, and gender in this sample?

The outputs support descriptive analysis and hypotheses for further testing. They do not establish causal business impact.

## Quick start: no external dependencies

Requires Python 3.10+ with SQLite window-function support (SQLite 3.25+, included in standard modern Python builds).

```bash
git clone https://github.com/AYUSHREALL/Customer-Trends-Analysis.git
cd Customer-Trends-Analysis
python analysis_pipeline.py
python -m unittest discover -s tests -v
```

Results are written to `outputs/verified_analysis/`. The cleaned analysis subset is generated locally; small report exports and findings are committed for review.

For another CSV with the same required fields:

```bash
python analysis_pipeline.py --input path/to/input.csv --output path/to/results
```

The pipeline does not modify the source file or connect to an external database. SQL execution in this portable workflow uses a fresh in-memory SQLite database.

## Additions in this fork

- A command-line workflow that cleans the data, executes six SQL analyses, and exports CSV/JSON/Markdown results.
- Checks for required columns, unique positive customer IDs, finite positive purchase amounts, nonnegative integer purchase history, valid categorical fields, and review-rating bounds.
- Category-median imputation with a global-median fallback and explicit tracking of imputed and unresolved ratings. If all ratings are absent, missing values stay missing.
- CTEs, window functions, conditional aggregation, and deterministic product ranking for tied purchase counts. The original queries also demonstrate subqueries.
- Corrected findings, including subscription comparisons and explicit prior-purchase segment definitions.
- Thirteen automated tests covering input rejection, imputation edge cases, ranking ties, numerical findings, and source-file preservation.
- GitHub Actions to run tests and check reproducibility of committed results.

## Dataset and limitations

The bundled classroom dataset, `customer_shopping_behavior.csv`, contains **3,900 rows and 18 original columns**. The current repository does not establish its original collection or sampling methodology. Do not describe it as a live business engagement or data collected by the project authors.

Each customer ID appears once. Fields include purchase amount, category, subscription status, payment method, and prior-purchase count, but there are **no transaction dates or payment authorization/settlement events**. This dataset cannot establish longitudinal retention cohorts, payment success/failure rates, or payment reconciliation.

The portable workflow keeps ten fields needed for its analysis and adds an imputation flag. The original notebook retains a broader transformation workflow, including age groups and purchase-frequency mappings.

## Verified findings

| Measure | Result |
| --- | ---: |
| Rows / original columns | 3,900 / 18 |
| Missing review ratings before / after cleaning | 37 / 0 |
| Subscribed / nonsubscribed customers | 1,053 / 2,847 |
| Average purchase, subscribed | USD 59.49 |
| Average purchase, nonsubscribed | USD 59.87 |
| Nonsubscribed customers with more than five prior purchases | 2,518 |
| Revenue from male-customer records | USD 157,890 |
| Revenue from female-customer records | USD 75,191 |

**Interpretation:** Frequent buyers without a subscription form a segment worth investigating for a targeted conversion experiment. This is a hypothesis, not demonstrated conversion lift. The sample does not show higher average purchase value among subscribers.

The earlier README incorrectly described female customers as generating more total revenue and new customers as the largest segment. Under the original SQL definitions, there are 83 records with one prior purchase, 701 with two to ten, and 3,116 with more than ten. The new analysis uses explicit history ranges instead of assuming these labels establish loyalty or retention.

See [generated findings](outputs/verified_analysis/findings.md) and [quality summary](outputs/verified_analysis/quality_summary.json). The test suite checks these numerical results against the bundled data.

## SQL reports

| File | Question / technique |
| --- | --- |
| `sql/01_subscription_comparison.sql` | Purchase values and revenue shares; CTE and window totals |
| `sql/02_repeat_buyer_opportunity.sql` | Frequent-buyer segments; conditional aggregation |
| `sql/03_top_products_by_category.sql` | Top three per category; ROW_NUMBER with deterministic ties |
| `sql/04_purchase_history_segments.sql` | Prior-purchase ranges; CASE and aggregation |
| `sql/05_payment_method_mix.sql` | Recorded method mix; no processing-outcome claims |
| `sql/06_revenue_by_gender.sql` | Revenue and purchase-value comparison |

`customer_trends_sql_queries.sql` preserves the original PostgreSQL queries, including a CTE, ROW_NUMBER ranking, and above-average-purchase subqueries.

## Original notebook and Power BI workflow

Install the original notebook dependencies with `python -m pip install -r requirements.txt`, then open `Customer_Trends_Analysis.ipynb`. Database export cells use environment variables and skip exports when the corresponding password is absent. SQL Server export also requires a separately installed ODBC driver.

The included `customer_trends_dashboard.pbix` is retained from the classroom project and needs Power BI Desktop or another compatible Power BI environment. The new portable exports do not automatically refresh that existing PBIX file.

## Files

- `analysis_pipeline.py`: reproducible standard-library analysis.
- `sql/`: six report queries.
- `tests/test_analysis_pipeline.py`: thirteen cleaning and SQL tests.
- `outputs/verified_analysis/`: small report tables, audit, and findings.
- `.github/workflows/analytics.yml`: tests and reproducibility checks.
- `Customer_Trends_Analysis.ipynb`: original preparation/export notebook.
- `customer_trends_sql_queries.sql`: original PostgreSQL query file.
- `customer_trends_dashboard.pbix`: original Power BI artifact.
- `customer_shopping_behavior.csv`: bundled classroom dataset.
- `requirements.txt`: original notebook dependencies.

No measured runtime-reduction percentage, revenue uplift, or production usage is claimed.
