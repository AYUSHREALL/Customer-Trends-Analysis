SELECT gender, COUNT(*) AS customers,
       ROUND(SUM(purchase_amount), 2) AS revenue,
       ROUND(AVG(purchase_amount), 2) AS average_purchase
FROM customer
GROUP BY gender
ORDER BY revenue DESC, gender ASC;
