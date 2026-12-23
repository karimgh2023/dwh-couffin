-- National consumer price index (INS), base 100 in 2015.
-- Third fact table: it shares dim_date with the other two.
-- Never mixed with fact_prices: other place, other grain, other unit.

CREATE TABLE IF NOT EXISTS dwh.dim_category (
    category_key serial      PRIMARY KEY,
    category     varchar(20) NOT NULL UNIQUE,   -- same values as dim_product.category, plus all_food
    label_fr     varchar(40) NOT NULL
);

-- Grain: one food group, one month (dated on the first day), whole country.
CREATE TABLE IF NOT EXISTS dwh.fact_price_index (
    date_key     integer      NOT NULL REFERENCES dwh.dim_date,
    category_key integer      NOT NULL REFERENCES dwh.dim_category,
    index_value  numeric(8,3) NOT NULL CHECK (index_value > 0),
    PRIMARY KEY (date_key, category_key)
);
CREATE INDEX IF NOT EXISTS ix_fact_price_index_category
    ON dwh.fact_price_index (category_key);
