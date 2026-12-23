-- OLAP operations on the warehouse.
-- docker compose exec dwh psql -U dwh -d couffin -f /docker-entrypoint-initdb.d/olap/olap_queries.sql

SET search_path TO dwh;

\echo 1. ROLL-UP: tonnage by category, then by year, then in total
SELECT d.year, p.category, sum(f.quantity_tonnes) AS tonnes
FROM fact_prices f
JOIN dim_date d USING (date_key)
JOIN dim_product p USING (product_key)
WHERE f.quantity_tonnes IS NOT NULL
GROUP BY ROLLUP (d.year, p.category)
ORDER BY d.year, p.category;

\echo 2. DRILL-DOWN: from the year 2022 to its quarters, for one product
SELECT d.year, d.quarter, round(avg(f.retail_avg), 2) AS retail_tnd
FROM fact_prices f
JOIN dim_date d USING (date_key)
JOIN dim_product p USING (product_key)
WHERE p.product_name = 'Pomme de terre' AND d.year = 2022
GROUP BY d.year, d.quarter
ORDER BY d.quarter;

\echo 3. SLICE: one value of one dimension (season = summer)
SELECT p.category, round(avg(f.retail_avg), 2) AS retail_tnd
FROM fact_prices f
JOIN dim_date d USING (date_key)
JOIN dim_product p USING (product_key)
WHERE d.season = 'summer'
GROUP BY p.category
ORDER BY p.category;

\echo 4. DICE: a sub-cube on two dimensions (2 products, 2 years)
SELECT p.product_name, d.year, round(avg(f.retail_avg), 2) AS retail_tnd
FROM fact_prices f
JOIN dim_date d USING (date_key)
JOIN dim_product p USING (product_key)
WHERE p.product_name IN ('Oignon', 'Pomme de terre') AND d.year IN (2021, 2022)
GROUP BY p.product_name, d.year
ORDER BY p.product_name, d.year;

\echo 5. CUBE: every combination of category and season
SELECT p.category, d.season, sum(f.quantity_tonnes) AS tonnes
FROM fact_prices f
JOIN dim_date d USING (date_key)
JOIN dim_product p USING (product_key)
WHERE f.quantity_tonnes IS NOT NULL
GROUP BY CUBE (p.category, d.season)
ORDER BY p.category, d.season;

\echo 6. DRILL-ACROSS: both fact tables, joined through the shared dimensions
-- Each fact table is aggregated to the same grain first (month, market).
-- Joining them directly would repeat each day of weather once per product.
WITH prices AS (
    SELECT d.year, d.month, f.location_key, round(avg(f.retail_avg), 2) AS retail_tnd
    FROM fact_prices f
    JOIN dim_date d USING (date_key)
    JOIN dim_product p USING (product_key)
    WHERE p.product_name = 'Piment piquant' AND d.year = 2022
    GROUP BY d.year, d.month, f.location_key
), weather AS (
    SELECT d.year, d.month, w.location_key,
           round(avg(w.temp_mean_c), 1) AS temp_c, sum(w.precipitation_mm) AS rain_mm
    FROM fact_weather w
    JOIN dim_date d USING (date_key)
    GROUP BY d.year, d.month, w.location_key
)
SELECT year, month, retail_tnd, temp_c, rain_mm
FROM prices JOIN weather USING (year, month, location_key)
ORDER BY month;
