WITH segmented AS (
    SELECT purchase_amount,
           CASE WHEN previous_purchases <= 1 THEN '0-1 prior purchases'
                WHEN previous_purchases <= 10 THEN '2-10 prior purchases'
                ELSE '11+ prior purchases' END AS history_segment
    FROM customer
)
SELECT history_segment, COUNT(*) AS customers,
       ROUND(AVG(purchase_amount), 2) AS average_purchase,
       ROUND(SUM(purchase_amount), 2) AS revenue
FROM segmented
GROUP BY history_segment
ORDER BY history_segment;
