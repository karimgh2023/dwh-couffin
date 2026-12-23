"""KPIs: read the warehouse with SQL, then calculate the indicators with pandas."""
import numpy as np
import pandas as pd

# Kilos per week in a typical basket. This is our assumption: change it here.
BASKET = {"Poulet (PAC)": 2, "Pomme de terre": 3, "Oignon": 2,
          "Piment piquant": 1, "Pomme": 1, "Sardine": 1}

SAME_MONTHS = range(5, 11)          # May to October: covered in both 2020 and 2022
HOT_DAY = 40                        # degrees C
HOT_SPELL = 3                       # consecutive hot days
WINDOW = 30                         # days compared before Ramadan


def read(connection, sql):
    with connection.cursor() as cursor:
        cursor.execute(sql)
        return pd.DataFrame(cursor.fetchall(), columns=[c.name for c in cursor.description])


def load_prices(connection):
    df = read(connection, """
        SELECT d.full_date, d.year, d.month, d.is_ramadan,
               p.product_name AS product, p.category,
               f.quantity_tonnes::float AS quantity,
               f.wholesale_avg::float   AS wholesale,
               f.retail_avg::float      AS retail
        FROM dwh.fact_prices f
        JOIN dwh.dim_date    d USING (date_key)
        JOIN dwh.dim_product p USING (product_key)
        ORDER BY d.full_date""")
    df["full_date"] = pd.to_datetime(df["full_date"])
    df["period"] = df["full_date"].dt.to_period("M")
    return df


def load_ramadan(connection):
    df = read(connection, """
        SELECT year, min(full_date) AS start, max(full_date) AS end
        FROM dwh.dim_date WHERE is_ramadan GROUP BY year ORDER BY year""")
    return df.assign(start=pd.to_datetime(df["start"]), end=pd.to_datetime(df["end"]))


def load_temperature(connection):
    df = read(connection, """
        SELECT d.full_date, w.temp_max_c::float AS temp_max
        FROM dwh.fact_weather w JOIN dwh.dim_date d USING (date_key)
        ORDER BY d.full_date""")
    return df.assign(full_date=pd.to_datetime(df["full_date"])).set_index("full_date")["temp_max"]


def load_monthly(connection):
    """Monthly prices, already aggregated in the materialized view."""
    df = read(connection, """
        SELECT make_date(m.year, m.month, 1) AS month_start,
               p.product_name AS product, m.retail_avg::float AS retail
        FROM dwh.mv_monthly_prices m
        JOIN dwh.dim_product p USING (product_key)""")
    df["period"] = pd.to_datetime(df["month_start"]).dt.to_period("M")
    return df


def basket_cost(monthly):
    """Monthly cost of each basket product; only months where all are priced."""
    kept = monthly[monthly["product"].isin(BASKET)]
    monthly = kept.pivot(index="period", columns="product", values="retail")
    return (monthly * pd.Series(BASKET)).dropna()[list(BASKET)]


def same_months_change(prices):
    """Retail price change in %, May-October 2022 against May-October 2020."""
    kept = prices[prices["month"].isin(SAME_MONTHS)]
    mean = kept.groupby(["product", "year"])["retail"].mean().unstack()
    return (100 * (mean[2022] / mean[2020] - 1)).dropna().sort_values()


def basket_change(cost):
    total = cost.sum(axis=1)
    kept = total[total.index.month.isin(SAME_MONTHS)]
    mean = kept.groupby(kept.index.year).mean()
    return 100 * (mean[2022] / mean[2020] - 1)


def margins(prices):
    """Daily retailer margin, as a share of the retail price."""
    df = prices.dropna(subset=["wholesale", "retail"]).copy()
    df["margin"] = 100 * (df["retail"] - df["wholesale"]) / df["retail"]
    return df


def volatility(prices):
    """Coefficient of variation of the retail price, 2020-2022, in %."""
    by_product = prices[prices["year"] >= 2020].groupby("product")["retail"]
    return (100 * by_product.std() / by_product.mean()).sort_values()


def supply_effect(prices):
    """Rank correlation between tonnage and wholesale price inside each month.

    Values are divided by their monthly mean first: otherwise the season alone
    (summer = abundant and cheap) would create the correlation.
    """
    df = prices[prices["year"] >= 2020].dropna(subset=["quantity", "wholesale"])
    result = {}
    for product, rows in df.groupby("product"):
        by_month = rows.groupby("period")
        quantity = rows["quantity"] / by_month["quantity"].transform("mean")
        price = rows["wholesale"] / by_month["wholesale"].transform("mean")
        result[product] = quantity.rank().corr(price.rank())
    return pd.Series(result).sort_values(ascending=False)


def ramadan_effect(prices, ramadan, minimum=5):
    """Median price during Ramadan against the 30 days before, in %.

    2020 is absent: that year the prices only start in the middle of Ramadan.
    """
    columns = {}
    for period in ramadan.itertuples():
        before = prices[prices["full_date"].between(
            period.start - pd.Timedelta(days=WINDOW), period.start - pd.Timedelta(days=1))]
        during = prices[prices["full_date"].between(period.start, period.end)]
        b = before.groupby("product")["retail"].agg(["median", "count"])
        r = during.groupby("product")["retail"].agg(["median", "count"])
        change = 100 * (r["median"] / b["median"] - 1)
        columns[period.year] = change[(b["count"] >= minimum) & (r["count"] >= minimum)]
    return pd.DataFrame(columns).dropna(how="all", axis=1).dropna()


def heat_effect(prices, temperature):
    """Median price change around the start of a hot spell and of ordinary summer days."""
    hot = temperature >= HOT_DAY
    groups = (hot != hot.shift()).cumsum()[hot]
    spells = [days.index[0] for _, days in temperature[hot].groupby(groups)
              if len(days) >= HOT_SPELL]
    ordinary = temperature.index[temperature.index.month.isin([6, 7, 8, 9]) & ~hot]

    def change(series, day):
        before = series[day - pd.Timedelta(days=7):day - pd.Timedelta(days=1)]
        after = series[day + pd.Timedelta(days=3):day + pd.Timedelta(days=10)]
        if len(before) < 2 or len(after) < 2:
            return float("nan")
        return 100 * (after.mean() / before.mean() - 1)

    result = {}
    for product in list(BASKET) + ["Piment doux"]:
        series = prices[prices["product"] == product].set_index("full_date")["retail"]
        after_heat = pd.Series([change(series, d) for d in spells]).dropna()
        usual = pd.Series([change(series, d) for d in ordinary]).dropna()
        result[product] = {"heat": after_heat.median(), "usual": usual.median(),
                           "spells": len(after_heat)}
    return pd.DataFrame(result).T


def load_index(connection):
    """National index: one column per food group, one row per month."""
    df = read(connection, """
        SELECT d.full_date AS month, c.category, i.index_value::float AS value
        FROM dwh.fact_price_index i
        JOIN dwh.dim_date     d USING (date_key)
        JOIN dwh.dim_category c USING (category_key)
        ORDER BY d.full_date""")
    df["month"] = pd.to_datetime(df["month"]).dt.to_period("M")
    return df.pivot(index="month", columns="category", values="value")


def ramadan_days(ramadan, months):
    """Share of each month that falls in Ramadan, from 0 to 1."""
    days = pd.DatetimeIndex([])
    for period in ramadan.itertuples():
        days = days.append(pd.date_range(period.start, period.end))
    count = days.to_period("M").value_counts()
    return pd.Series([count.get(m, 0) / m.days_in_month for m in months], index=months)


def national_change(index, ramadan):
    """Index during Ramadan against the last month entirely before it, in %."""
    share = ramadan_days(ramadan, index.index)
    result = {}
    for year in sorted(set(share[share > 0].index.year)):
        inside = share[(share > 0) & (share.index.year == year)]
        weights = inside * inside.index.days_in_month
        during = index.loc[inside.index].mul(weights, axis=0).sum() / weights.sum()
        result[year] = 100 * (during / index.loc[inside.index[0] - 1] - 1)
    return pd.DataFrame(result)


def national_effect(index, ramadan):
    """Effect of a full month of Ramadan on prices, once the season is removed.

    Linear regression of the monthly price change on the calendar month (the
    season) and on the change in the share of Ramadan days. It is possible
    because Ramadan moves back about 11 days a year: from 2015 to 2020 it falls
    in different months. The interval is the usual 95% one.
    """
    change = np.log(index).diff().dropna()
    share = ramadan_days(ramadan, index.index).diff().loc[change.index]
    season = [(change.index.month == m).astype(float) for m in range(1, 13)]
    x = np.column_stack([share] + season)
    inverse = np.linalg.inv(x.T @ x)
    result = {}
    for group in change:
        y = change[group].to_numpy()
        coefficients = inverse @ x.T @ y
        residuals = y - x @ coefficients
        variance = residuals @ residuals / (len(y) - x.shape[1])
        error = 1.96 * np.sqrt(variance * inverse[0, 0])
        low, effect, high = coefficients[0] + np.array([-error, 0, error])
        result[group] = {"effect": 100 * (np.exp(effect) - 1),
                         "low": 100 * (np.exp(low) - 1), "high": 100 * (np.exp(high) - 1)}
    return pd.DataFrame(result).T
