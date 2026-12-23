"""Draw the dashboards from the warehouse: python -m dashboard.run"""
import psycopg2

from etl.config import DB, OUTPUT

from . import charts, kpi


def main():
    connection = psycopg2.connect(**DB)
    try:
        prices = kpi.load_prices(connection)
        monthly = kpi.load_monthly(connection)
        ramadan = kpi.load_ramadan(connection)
        temperature = kpi.load_temperature(connection)
        index = kpi.load_index(connection)
    finally:
        connection.close()
    if prices.empty or temperature.empty:
        raise SystemExit("The warehouse is empty. Run the ETL first: python -m etl.run")

    OUTPUT.mkdir(exist_ok=True)
    cost = kpi.basket_cost(monthly)
    margins = kpi.margins(prices)
    charts.overview(OUTPUT / "1_vue_ensemble.png", cost, kpi.same_months_change(prices),
                    kpi.basket_change(cost),
                    margins.loc[margins["year"] >= 2020, "margin"].mean(), kpi.BASKET, ramadan)
    charts.margin_page(OUTPUT / "2_marges.png", margins, kpi.volatility(prices))
    charts.drivers_page(OUTPUT / "3_facteurs.png", kpi.supply_effect(prices),
                        kpi.ramadan_effect(prices, ramadan), kpi.heat_effect(prices, temperature))
    charts.national_page(OUTPUT / "4_ramadan_national.png", index, ramadan,
                         kpi.national_change(index, ramadan), kpi.national_effect(index, ramadan))
    print("4 dashboards saved in the output folder")


if __name__ == "__main__":
    main()
