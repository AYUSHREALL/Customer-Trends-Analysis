SELECT payment_method, COUNT(*) AS purchases,
       ROUND(SUM(purchase_amount), 2) AS revenue,
       ROUND(AVG(purchase_amount), 2) AS average_purchase
FROM customer
GROUP BY payment_method
ORDER BY purchases DESC, payment_method ASC;
