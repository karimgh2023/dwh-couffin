"""Transform: clean the sources with pandas and shape them for the warehouse."""
import pandas as pd

PRICE_COLS = ["pgmin", "pgmax", "pdmin", "pdmax"]   # pg = wholesale, pd = retail
PAIRS = [("pgmin", "pgmax"), ("pdmin", "pdmax")]

# A price 7 times above or below the product's usual price is a typing error
# (a missing or extra digit). Real price peaks in these files stay under 6 times.
TYPO_FACTOR = 7
WINDOW = 31                                          # observations around each day


def date_key(dates):
    return dates.dt.strftime("%Y%m%d").astype(int)


def is_typo(price, product):
    """True where a price is far from its product's median around that day.

    Rows must be sorted by product, then date.
    """
    usual = (price.groupby(product)
             .rolling(WINDOW, center=True, min_periods=5).median()
             .reset_index(level=0, drop=True))
    ratio = price / usual
    return (ratio >= TYPO_FACTOR) | (ratio <= 1 / TYPO_FACTOR)


def clean_prices(raw, products):
    """Return (clean rows, log of every correction)."""
    df = raw.copy()
    log = []

    def record(mask, issue, action, columns):
        if mask.any():
            rows = df.loc[mask, ["date", "type", "source_file"]].copy()
            rows["issue"], rows["action"] = issue, action
            rows["old_values"] = df.loc[mask, columns].astype(str).agg(" / ".join, axis=1)
            log.append(rows)

    # 1. Names and dates
    df["type"] = df["type"].str.strip()
    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d")
    unknown = set(df["type"]) - set(products["raw_name"])
    if unknown:
        raise ValueError(f"Products missing from source.products: {sorted(unknown)}")

    # 2. Zero means "not sold that day", so it becomes empty
    numeric = ["qte"] + PRICE_COLS
    df[numeric] = df[numeric].astype(float)
    df[numeric] = df[numeric].where(df[numeric] > 0)

    # 3. Typing errors: compare each price with the product's median around that day
    df = df.sort_values(["type", "date"]).reset_index(drop=True)
    for low, high in PAIRS:
        typo = pd.Series(False, index=df.index)
        for col in (low, high):
            typo |= is_typo(df[col], df["type"])
        record(typo, "typing error", "price pair emptied", [low, high])
        df.loc[typo, [low, high]] = float("nan")

    # 4. Min and max entered the wrong way round
    for low, high in PAIRS:
        swapped = df[low] > df[high]
        record(swapped, "min above max", "min and max swapped", [low, high])
        df.loc[swapped, [low, high]] = df.loc[swapped, [high, low]].to_numpy()

    # 5. Drop rows with no price left, then duplicates
    df = df.dropna(subset=PRICE_COLS, how="all")
    df = df.drop_duplicates(["date", "type"], keep="last")

    # 6. Clean names, and millimes to dinars
    df = df.merge(products, left_on="type", right_on="raw_name", validate="many_to_one")
    df[PRICE_COLS] = df[PRICE_COLS] / 1000
    df["date_key"] = date_key(df["date"])
    df = df.rename(columns={
        "qte": "quantity_tonnes", "pgmin": "wholesale_min", "pgmax": "wholesale_max",
        "pdmin": "retail_min", "pdmax": "retail_max"})

    corrections = pd.concat(log, ignore_index=True) if log else pd.DataFrame()
    return df, corrections


def build_dates(first_year, last_year, calendar):
    """One row per day, with season, Ramadan and Aid."""
    d = pd.DataFrame({"full_date": pd.date_range(f"{first_year}-01-01", f"{last_year}-12-31")})
    dt = d["full_date"].dt
    d["date_key"] = date_key(d["full_date"])
    d["day"], d["month"], d["month_name"] = dt.day, dt.month, dt.month_name()
    d["quarter"], d["year"] = dt.quarter, dt.year
    d["day_of_week"], d["day_name"] = dt.dayofweek + 1, dt.day_name()
    d["is_weekend"] = d["day_of_week"] >= 6
    d["season"] = d["month"].map(lambda m: ["winter", "spring", "summer", "autumn"][m % 12 // 3])
    d["is_ramadan"], d["event_name"] = False, "None"
    for period in calendar.itertuples():
        inside = d["full_date"].between(period.start, period.end)
        d.loc[inside, "event_name"] = period.event
        if period.event == "Ramadan":
            d.loc[inside, "is_ramadan"] = True
    return d


def clean_weather(raw):
    df = raw.rename(columns={
        "temperature_2m_min": "temp_min_c", "temperature_2m_max": "temp_max_c",
        "temperature_2m_mean": "temp_mean_c", "precipitation_sum": "precipitation_mm",
        "wind_speed_10m_max": "wind_max_kmh"})
    df["date_key"] = date_key(df["time"])
    return df.dropna(subset=["temp_min_c", "temp_max_c"])


def clean_price_index(raw, groups):
    """From the wide INS sheet to one row per food group and month."""
    header = next(i for i, value in raw[1].items() if value == "POND")
    months = pd.to_datetime(raw.loc[header].iloc[2:], errors="coerce").dropna()
    # One month is dated the 2nd in the file, and yearly averages have no date:
    # keep dated columns only, and bring them back to the first of the month
    months = months.dt.to_period("M").dt.to_timestamp()
    titles = raw[0].astype(str).str.strip()
    rows = []
    for title, (category, label) in groups.items():
        values = raw.loc[titles == title, months.index]
        if len(values) != 1:
            raise ValueError(f"INS file: expected one row '{title}', found {len(values)}")
        filled = values.iloc[0].dropna().astype(float)      # later months are empty
        rows.append(pd.DataFrame({"month": months[filled.index].values, "category": category,
                                  "label_fr": label, "index_value": filled.values}))
    df = pd.concat(rows, ignore_index=True)
    if df.duplicated(["month", "category"]).any():
        raise ValueError("INS file: the same month appears twice")
    df["index_value"] = df["index_value"].round(3)
    df["date_key"] = date_key(df["month"])
    return df
