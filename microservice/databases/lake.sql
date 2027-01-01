CREATE EXTERNAL TABLE purchase_events (
  id             string,
  type           string,
  time           timestamp,
  correlationid  string,
  data           string
)
PARTITIONED BY (day string)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
LOCATION 's3://our-cinema-lake/raw/purchases/';

SELECT json_extract_scalar(data, '$.showtimeId') AS showtime, COUNT(*) AS purchases
  FROM purchase_events
 WHERE day = '2026-11-27' AND type = 'PurchaseConfirmed'
 GROUP BY 1;
