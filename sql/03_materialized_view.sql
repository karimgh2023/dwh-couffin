-- Materialized view: monthly prices per product and market.
-- The dashboards read months, not days, so the aggregation is stored once
-- and refreshed at the end of each ETL run (see etl/load.py).

CREATE MATERIALIZED VIEW IF NOT EXISTS dwh.mv_monthly_prices AS
SELECT d.year, d.month, f.product_key, f.location_key,
       count(*)               AS days_recorded,
       sum(f.quantity_tonnes) AS quantity_tonnes,
       avg(f.wholesale_avg)   AS wholesale_avg,
       avg(f.retail_avg)      AS retail_avg
FROM dwh.fact_prices f
JOIN dwh.dim_date d USING (date_key)
GROUP BY d.year, d.month, f.product_key, f.location_key;

CREATE UNIQUE INDEX IF NOT EXISTS ux_mv_monthly_prices
    ON dwh.mv_monthly_prices (year, month, product_key, location_key);
