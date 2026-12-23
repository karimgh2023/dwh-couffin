-- Data warehouse "couffin": food prices in Tunisia.
-- Constellation schema: fact tables of different grains sharing dimensions.
-- The third fact table, the national price index, is in 04_price_index.sql.
-- Prices are in Tunisian dinars (TND); the sources give millimes (1 TND = 1000).

CREATE SCHEMA IF NOT EXISTS dwh;
SET search_path TO dwh;

-- ---------------------------------------------------------------- dimensions

-- One row per calendar day
CREATE TABLE dim_date (
    date_key     integer     PRIMARY KEY,          -- YYYYMMDD, e.g. 20221021
    full_date    date        NOT NULL UNIQUE,
    day          smallint    NOT NULL CHECK (day BETWEEN 1 AND 31),
    month        smallint    NOT NULL CHECK (month BETWEEN 1 AND 12),
    month_name   varchar(10) NOT NULL,
    quarter      smallint    NOT NULL CHECK (quarter BETWEEN 1 AND 4),
    year         smallint    NOT NULL,
    day_of_week  smallint    NOT NULL CHECK (day_of_week BETWEEN 1 AND 7),  -- 1 = Monday
    day_name     varchar(10) NOT NULL,
    is_weekend   boolean     NOT NULL,
    season       varchar(10) NOT NULL,
    is_ramadan   boolean     NOT NULL DEFAULT false,
    event_name   varchar(50) NOT NULL DEFAULT 'None'   -- e.g. Aid el-Fitr
);

-- One row per product sold
CREATE TABLE dim_product (
    product_key   serial      PRIMARY KEY,
    product_name  varchar(50) NOT NULL UNIQUE,         -- cleaned name
    category      varchar(20) NOT NULL
                  CHECK (category IN ('vegetable', 'fruit', 'fish', 'meat')),
    unit          varchar(10) NOT NULL DEFAULT 'kg',
    has_wholesale boolean     NOT NULL                 -- false: retail prices only
);

-- One row per market
CREATE TABLE dim_location (
    location_key  serial       PRIMARY KEY,
    city          varchar(50)  NOT NULL UNIQUE,
    governorate   varchar(50)  NOT NULL,
    latitude      numeric(8,5) NOT NULL CHECK (latitude  BETWEEN -90  AND 90),
    longitude     numeric(8,5) NOT NULL CHECK (longitude BETWEEN -180 AND 180)
);

-- --------------------------------------------------------------------- facts

-- Grain: one product, in one market, on one day.
-- NULL means "not sold" or "not recorded"; it is never stored as 0.
CREATE TABLE fact_prices (
    date_key       integer NOT NULL REFERENCES dim_date,
    product_key    integer NOT NULL REFERENCES dim_product,
    location_key   integer NOT NULL REFERENCES dim_location,
    quantity_tonnes numeric(8,2) CHECK (quantity_tonnes > 0),
    wholesale_min  numeric(8,3) CHECK (wholesale_min > 0),
    wholesale_max  numeric(8,3),
    retail_min     numeric(8,3) CHECK (retail_min > 0),
    retail_max     numeric(8,3),
    -- Averages are computed by the database, so they always match min and max
    wholesale_avg  numeric(8,3) GENERATED ALWAYS AS ((wholesale_min + wholesale_max) / 2) STORED,
    retail_avg     numeric(8,3) GENERATED ALWAYS AS ((retail_min + retail_max) / 2) STORED,
    PRIMARY KEY (date_key, product_key, location_key),
    CHECK (wholesale_min <= wholesale_max),
    CHECK (retail_min <= retail_max),
    CHECK ((wholesale_min IS NULL) = (wholesale_max IS NULL)),
    CHECK ((retail_min IS NULL) = (retail_max IS NULL))
);
CREATE INDEX ix_fact_prices_product  ON fact_prices (product_key);
CREATE INDEX ix_fact_prices_location ON fact_prices (location_key);

-- Grain: one market, on one day.
CREATE TABLE fact_weather (
    date_key         integer NOT NULL REFERENCES dim_date,
    location_key     integer NOT NULL REFERENCES dim_location,
    temp_min_c       numeric(4,1),
    temp_max_c       numeric(4,1),
    temp_mean_c      numeric(4,1),
    precipitation_mm numeric(6,1) CHECK (precipitation_mm >= 0),
    wind_max_kmh     numeric(5,1) CHECK (wind_max_kmh >= 0),
    PRIMARY KEY (date_key, location_key),
    CHECK (temp_min_c <= temp_max_c)
);
CREATE INDEX ix_fact_weather_location ON fact_weather (location_key);

-- ---------------------------------------------------------------------- view

-- Retailer margin, as a share of the retail price (vegetables and fruit only).
-- A percentage cannot be summed, so it is calculated here and not stored.
CREATE VIEW v_margin AS
SELECT d.full_date, d.year, d.month, d.is_ramadan,
       p.product_name, p.category, l.city,
       f.wholesale_avg, f.retail_avg,
       f.retail_avg - f.wholesale_avg AS margin_tnd,
       round(100 * (f.retail_avg - f.wholesale_avg) / f.retail_avg, 1) AS margin_pct
FROM fact_prices f
JOIN dim_date     d USING (date_key)
JOIN dim_product  p USING (product_key)
JOIN dim_location l USING (location_key)
WHERE f.wholesale_avg IS NOT NULL
  AND f.retail_avg IS NOT NULL;
