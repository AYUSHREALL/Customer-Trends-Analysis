WITH ranked AS (
    SELECT category, item_purchased, COUNT(*) AS purchases,
           ROW_NUMBER() OVER (
               PARTITION BY category
               ORDER BY COUNT(*) DESC, item_purchased ASC
           ) AS product_rank
    FROM customer
    GROUP BY category, item_purchased
)
SELECT category, product_rank, item_purchased, purchases
FROM ranked
WHERE product_rank <= 3
ORDER BY category, product_rank;
