WITH summary AS (
    SELECT subscription_status,
           COUNT(*) AS customers,
           ROUND(AVG(purchase_amount), 2) AS average_purchase,
           ROUND(SUM(purchase_amount), 2) AS revenue
    FROM customer
    GROUP BY subscription_status
)
SELECT subscription_status, customers, average_purchase, revenue,
       ROUND(100.0 * customers / SUM(customers) OVER (), 2) AS customer_share_pct,
       ROUND(100.0 * revenue / SUM(revenue) OVER (), 2) AS revenue_share_pct
FROM summary
ORDER BY subscription_status;
