SELECT subscription_status,
       COUNT(*) AS customers,
       ROUND(AVG(purchase_amount), 2) AS average_purchase,
       SUM(CASE WHEN discount_applied = 'Yes' THEN 1 ELSE 0 END) AS discount_users
FROM customer
WHERE previous_purchases > 5
GROUP BY subscription_status
ORDER BY subscription_status;
