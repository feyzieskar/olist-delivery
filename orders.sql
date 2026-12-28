-- Aggregate both one-to-many relationships before joining.
CREATE VIEW orders AS
WITH baskets AS (
    SELECT order_id, count(*) AS items, count(DISTINCT seller_id) AS sellers,
           sum(price) AS value_brl, sum(freight_value) AS freight,
           min(seller_state) AS origin
    FROM read_csv_auto('data/olist_order_items_dataset.csv')
    LEFT JOIN read_csv_auto('data/olist_sellers_dataset.csv') AS dim USING (seller_id)
    GROUP BY order_id
), reviews AS (
    SELECT order_id, review_score AS score, review_answer_timestamp AS answered,
           count(*) OVER (PARTITION BY order_id) AS responses
    FROM read_csv_auto('data/olist_order_reviews_dataset.csv')
    QUALIFY row_number() OVER (
        PARTITION BY order_id ORDER BY review_answer_timestamp DESC, review_id DESC
    ) = 1
)
SELECT order_id, customer_unique_id AS buyer, customer_state AS destination,
       order_status, order_purchase_timestamp AS purchased,
       order_delivered_customer_date AS delivered,
       order_estimated_delivery_date::DATE AS promised,
       promised - purchased::DATE AS allowance,
       delivered::DATE - purchased::DATE AS duration,
       delivered::DATE - promised AS delay,
       items, sellers, IF(sellers = 1, origin, 'multi') AS source_state,
       value_brl, freight, score, answered, responses,
       CASE
           WHEN order_status <> 'delivered' THEN '01 Other status'
           WHEN delivered IS NULL OR promised IS NULL OR purchased IS NULL
               OR delivered < purchased OR allowance < 0 THEN '02 Invalid dates'
           WHEN purchased < DATE '2017-01-01' OR purchased >= DATE '2018-08-01'
               THEN '03 Outside window'
           WHEN items IS NULL OR destination IS NULL THEN '04 Missing joins'
           ELSE '05 Included'
       END AS cohort
FROM read_csv_auto('data/olist_orders_dataset.csv')
LEFT JOIN read_csv_auto('data/olist_customers_dataset.csv') AS dim USING (customer_id)
LEFT JOIN baskets USING (order_id)
LEFT JOIN reviews USING (order_id);
