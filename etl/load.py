"""Load: write dimensions and facts with pygramETL."""
import pandas as pd
from pygrametl.tables import CachedDimension, FactTable

from .config import ROOT

PRICE_MEASURES = ["quantity_tonnes", "wholesale_min", "wholesale_max",
                  "retail_min", "retail_max"]
WEATHER_MEASURES = ["temp_min_c", "temp_max_c", "temp_mean_c",
                    "precipitation_mm", "wind_max_kmh"]


def to_rows(df, columns):
    """DataFrame to plain Python dicts, with empty values as None (SQL NULL)."""
    data = df[columns].astype(object)
    return data.where(data.notna(), None).to_dict("records")


def load_dates(dates):
    attributes = [c for c in dates.columns if c not in ("date_key", "full_date")]
    dim = CachedDimension(name="dim_date", key="date_key", prefill=True,
                          attributes=["full_date"] + attributes, lookupatts=["full_date"],
                          # the key is calculated from the date, not a counter
                          idfinder=lambda row, mapping: row["date_key"])
    dates = dates.assign(full_date=dates["full_date"].dt.date)
    for row in to_rows(dates, list(dates.columns)):
        dim.ensure(row)


def load_products(products, with_wholesale):
    dim = CachedDimension(name="dim_product", key="product_key", prefill=True,
                          attributes=["product_name", "category", "unit", "has_wholesale"],
                          lookupatts=["product_name"])
    products = products.assign(has_wholesale=products["product_name"].isin(with_wholesale))
    rows = to_rows(products, ["product_name", "category", "unit", "has_wholesale"])
    return {row["product_name"]: dim.ensure(row) for row in rows}


def load_location(location):
    dim = CachedDimension(name="dim_location", key="location_key", prefill=True,
                          attributes=["city", "governorate", "latitude", "longitude"],
                          lookupatts=["city"])
    return dim.ensure(dict(location))


def load_facts(connection, table, keys, measures, df):
    """Insert only the rows the table does not have yet (incremental load)."""
    connection.execute(f"SELECT {', '.join(keys)} FROM {table}")
    existing = set(connection.fetchalltuples())
    fact = FactTable(name=table, keyrefs=keys, measures=measures)
    inserted = 0
    for row in to_rows(df, keys + measures):
        if tuple(row[k] for k in keys) not in existing:
            fact.insert(row)
            inserted += 1
    return inserted


def run_script(connection, name):
    """Run a SQL file. Used for objects added after the database was created."""
    connection.execute((ROOT / "sql" / name).read_text(encoding="utf-8"))


def load_categories(index):
    dim = CachedDimension(name="dim_category", key="category_key", prefill=True,
                          attributes=["category", "label_fr"], lookupatts=["category"])
    rows = to_rows(index.drop_duplicates("category"), ["category", "label_fr"])
    return {row["category"]: dim.ensure(row) for row in rows}


def refresh_monthly_view(connection):
    """Create the materialized view if needed, then recalculate it."""
    run_script(connection, "03_materialized_view.sql")
    connection.execute("REFRESH MATERIALIZED VIEW dwh.mv_monthly_prices")
