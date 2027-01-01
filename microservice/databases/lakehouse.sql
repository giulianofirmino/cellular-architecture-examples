CREATE TABLE lakehouse.sales (
  purchase_id  STRING,
  showtime_id  STRING,
  movie      STRING,
  city     STRING,
  moment    TIMESTAMP,
  amount      DECIMAL(10, 2)
) USING iceberg
PARTITIONED BY (days(moment));

MERGE INTO lakehouse.sales v
USING new_sales n ON v.purchase_id = n.purchase_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *;

SELECT city, SUM(amount) AS revenue
  FROM lakehouse.sales TIMESTAMP AS OF '2026-11-01 00:00:00'
 GROUP BY city;
