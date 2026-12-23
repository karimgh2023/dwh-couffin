"""Run the whole ETL.

python -m etl.run          incremental: adds only new rows (also used the first time)
python -m etl.run --full   empties the fact tables, then reloads everything
"""
import argparse

import psycopg2
import pygrametl

from . import extract, load, transform
from .config import DB, INDEX_GROUPS, LOCATION, OUTPUT


def main():
    parser = argparse.ArgumentParser(description="Load the couffin data warehouse")
    parser.add_argument("--full", action="store_true", help="reload all facts")
    full = parser.parse_args().full

    connection = pygrametl.ConnectionWrapper(psycopg2.connect(**DB))
    try:
        load.run_script(connection, "04_price_index.sql")
        connection.execute("SET search_path TO dwh")
        connection.commit()

        # Extract
        raw = extract.prices()
        products = extract.products(connection)
        calendar = extract.calendar()
        raw_index = extract.price_index()
        print(f"Extract    {len(raw)} price rows, {len(products)} products, "
              f"{len(calendar)} calendar periods, 1 INS index file")

        # Transform
        prices, corrections = transform.clean_prices(raw, products)
        first, last = prices["date"].min(), prices["date"].max()
        index = transform.clean_price_index(raw_index, INDEX_GROUPS)
        dates = transform.build_dates(min(first.year, index["month"].min().year),
                                      last.year, calendar)
        OUTPUT.mkdir(exist_ok=True)
        corrections.to_csv(OUTPUT / "corrections.csv", index=False, encoding="utf-8-sig")
        print(f"Transform  {len(prices)} rows kept, {len(raw) - len(prices)} dropped "
              f"(no price), {len(corrections)} corrections in output/corrections.csv")

        # Load dimensions, then prices: all or nothing
        if full:
            connection.execute("TRUNCATE fact_prices, fact_weather, fact_price_index")
        load.load_dates(dates)
        with_wholesale = set(prices.loc[prices["wholesale_min"].notna(), "product_name"])
        product_keys = load.load_products(products, with_wholesale)
        location_key = load.load_location(LOCATION)
        prices["product_key"] = prices["product_name"].map(product_keys)
        prices["location_key"] = location_key
        added = load.load_facts(connection, "fact_prices",
                                ["date_key", "product_key", "location_key"],
                                load.PRICE_MEASURES, prices)
        index["category_key"] = index["category"].map(load.load_categories(index))
        added_index = load.load_facts(connection, "fact_price_index",
                                      ["date_key", "category_key"], ["index_value"], index)
        load.refresh_monthly_view(connection)
        connection.commit()
        print(f"Load       {added} new rows in fact_prices")
        print(f"Load       {added_index} new rows in fact_price_index")

        # Weather comes last: if the API is down, the prices are already saved
        weather = transform.clean_weather(extract.weather(first, last))
        weather["location_key"] = location_key
        added = load.load_facts(connection, "fact_weather", ["date_key", "location_key"],
                                load.WEATHER_MEASURES, weather)
        connection.commit()
        print(f"Load       {added} new rows in fact_weather")
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


if __name__ == "__main__":
    main()
