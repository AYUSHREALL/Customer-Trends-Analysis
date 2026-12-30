# Verified customer analysis

- Dataset: 3,900 rows; 18 original columns.
- Missing review ratings: 37 before cleaning; 0 after cleaning.

## Subscription comparison
| Subscription | Customers | Average purchase (USD) | Revenue (USD) |
| --- | ---: | ---: | ---: |
| Yes | 1053 | 59.49 | 62645.00 |
| No | 2847 | 59.87 | 170436.00 |

## Repeat-buyer opportunity
Repeat buyer here means Previous Purchases > 5; it is a dataset-defined segment, not a retention rate.
- Subscription Yes: 958 records.
- Subscription No: 2518 records.

## Revenue by gender
- Female: USD 75,191.00.
- Male: USD 157,890.00.

## Interpretation and limits
- Compare subscription conversion among frequent buyers as a hypothesis for further testing.
- These are descriptive associations. The data does not establish a subscription-caused increase in spending.
- This file has one observation per customer and no transaction timestamps. It cannot establish retention cohorts or payment success/failure rates.
- Payment method labels describe recorded purchases; no live card/UPI processing, settlement, or reconciliation is represented.
- Do not treat an observed segment size as measured business impact or extrapolate this sample to a live customer population.
