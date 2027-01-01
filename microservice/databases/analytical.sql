CREATE TABLE dim_movie   (movie_sk   INT PRIMARY KEY, title TEXT, genre TEXT, rating TEXT);
CREATE TABLE dim_cinema  (cinema_sk  INT PRIMARY KEY, name TEXT, city TEXT, state TEXT);
CREATE TABLE dim_data    (data_sk    INT PRIMARY KEY, data DATE, week_day TEXT, month INT, year INT, holiday BOOLEAN);
CREATE TABLE dim_customer (customer_sk INT PRIMARY KEY, age_range TEXT, city TEXT, customer_category TEXT);

CREATE TABLE sales_fact (
  movie_sk    INT REFERENCES dim_movie,
  cinema_sk   INT REFERENCES dim_cinema,
  data_sk     INT REFERENCES dim_data,
  customer_sk  INT REFERENCES dim_customer,
  tickets   INT,
  amount       NUMERIC(10, 2)
)
DISTKEY (movie_sk) SORTKEY (data_sk);

SELECT f.genre, c.city, SUM(v.tickets) AS tickets, SUM(v.amount) AS revenue
  FROM sales_fact v
  JOIN dim_movie  f ON f.movie_sk  = v.movie_sk
  JOIN dim_cinema c ON c.cinema_sk = v.cinema_sk
  JOIN dim_data   d ON d.data_sk   = v.data_sk
 WHERE d.year = 2026 AND d.week_day IN ('saturday', 'sunday')
 GROUP BY f.genre, c.city
 ORDER BY revenue DESC;
