# From farm to couffin: a food price data warehouse for Tunisia

What really drives food prices in Tunisia, and how much of the price does the retailer keep?

This project loads prices from the Sidi Bouzid market, the religious calendar and daily weather into a PostgreSQL data warehouse, then answers these questions with Matplotlib dashboards and an interactive Power BI report. A *couffin* is the traditional Tunisian shopping basket.

![Overview dashboard](docs/overview.png)

## Key findings

- **A typical basket cost 24% more in 2022 than in 2020**, comparing May to October in both years.
- **Retailers keep about 44% of the price of onions**, against 30 to 33% for the other vegetables and fruit. This is a gross margin: it includes transport, losses and other costs.
- **More supply goes with lower wholesale prices** for all 8 products measured, but the link is moderate (rank correlation from -0.13 to -0.40).
- **Ramadan raises food prices, but only slightly.** Nationally, from 2015 to 2020 and with the season removed: about +1% for food overall, +3% for fruit, and no established effect for meat. The local data alone are too short to separate Ramadan from the season.
- **There is no general rise after heatwaves**, although 6 to 8 episodes per product is weak evidence.

<details>
<summary>More dashboards</summary>

![Margins and volatility](docs/margins.png)
![Price drivers](docs/drivers.png)
![Ramadan, national index](docs/ramadan_national.png)

</details>

## Interactive Power BI report

![Power BI report: prices and margins](docs/powerbi_prices.png)

Two pages with filters by year, category and product. The model keeps the constellation, and its DAX measures give the same results as the Python dashboards. To use it, load the warehouse, open `powerbi/couffin.pbip` in Power BI Desktop, click **Refresh**, and sign in with the **Database** option and the user and password from your `.env` file.

## How it works

```mermaid
flowchart LR
    A[CSV: market prices] --> E
    B[TXT: religious calendar] --> E
    C[(PostgreSQL: product reference)] --> E
    D[API: Open-Meteo weather] --> E
    J[Excel: INS price index] --> E
    E[Extract] --> F[Transform<br/>pandas] --> G[Load<br/>pygramETL] --> H[(Data warehouse<br/>PostgreSQL)] --> I[Dashboards<br/>Matplotlib]
    H --> K[Interactive report<br/>Power BI]
```

- **Cleaning:** 9,931 raw rows become 8,628. Zeros meaning "not sold" are treated as missing, digit typos are detected against each product's usual price, and every correction is logged in `output/corrections.csv`.
- **Loading:** incremental by default, so running it again never creates duplicates. `--full` reloads all the facts.
- **Outliers:** each price is compared with the median of its neighbours in time. A single IQR range per product would reject 603 rows instead of 33, mostly real price changes, and still miss 2 typos (`python -m etl.compare_outliers`).
- **Automation:** one script runs the whole pipeline, and another schedules it daily on Windows.

## Data model

A constellation schema: three fact tables, one per grain, share their dimensions. Prices depend on the product but weather does not, so a single fact table would repeat the weather for every product. The national index is monthly and by food group, so it is never mixed with the market prices.

```mermaid
erDiagram
    dim_date ||--o{ fact_prices : ""
    dim_product ||--o{ fact_prices : ""
    dim_location ||--o{ fact_prices : ""
    dim_date ||--o{ fact_weather : ""
    dim_location ||--o{ fact_weather : ""
    dim_date ||--o{ fact_price_index : ""
    dim_category ||--o{ fact_price_index : ""
    fact_prices {
        int date_key PK
        int product_key PK
        int location_key PK
        numeric quantity_tonnes
        numeric wholesale_min_max_avg
        numeric retail_min_max_avg
    }
    fact_weather {
        int date_key PK
        int location_key PK
        numeric temp_min_max_mean
        numeric precipitation_mm
        numeric wind_max_kmh
    }
    fact_price_index {
        int date_key PK
        int category_key PK
        numeric index_value
    }
```

A materialized view, `mv_monthly_prices`, stores the monthly aggregation used by the dashboards and is refreshed after each load.

The file [`sql/olap/olap_queries.sql`](sql/olap/olap_queries.sql) shows roll-up, drill-down, slice, dice, cube and drill-across on this model:

```bat
docker compose exec dwh psql -U dwh -d couffin -f /docker-entrypoint-initdb.d/olap/olap_queries.sql
```

## Run it

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/), Python 3.14 and Git. These commands are for the Windows Command Prompt. Run them one at a time.

1. Get the project, then create your settings file and choose a password in it:

   ```bat
   git clone https://github.com/karimgh2023/dwh-couffin.git
   cd dwh-couffin
   copy .env.example .env
   notepad .env
   ```

2. Start the database. The tables are created the first time:

   ```bat
   docker compose up -d --wait
   ```

3. Install the Python libraries:

   ```bat
   py -3.14 -m venv "%USERPROFILE%\venvs\dwh"
   "%USERPROFILE%\venvs\dwh\Scripts\python" -m pip install -r requirements.txt
   ```

4. Load the warehouse and draw the dashboards, which are saved in `output/`:

   ```bat
   scripts\run_pipeline.bat
   ```

To run the pipeline every day at 20:00, run `scripts\schedule_daily.bat`. Docker Desktop must be running at that time.

| Command | What it does |
|---|---|
| `python -m etl.run` | Adds only the new rows |
| `python -m etl.run --full` | Empties the fact tables and reloads them |
| `python -m dashboard.run` | Redraws the dashboards |

Use the Python from the virtual environment for these commands.

## Project structure

```
data/raw/     source files (CSV, TXT, Excel)
sql/          schema, product reference, materialized view, OLAP queries
etl/          extract, transform, load
dashboard/    KPI calculations and charts
powerbi/      interactive Power BI report (project format)
scripts/      pipeline and daily schedule (Windows)
docs/         dashboard images shown above
```

## Limits of the data

- One market only, Sidi Bouzid. The results do not describe the whole country.
- No market data from July 2018 to April 2020. The gap is not filled with estimates: the INS index covers that period, but nationally and by food group.
- Fish and meat have retail prices only, so margins cover 8 vegetables and fruits.
- The basket quantities are an assumption. Change them in `dashboard/kpi.py`.

## Data sources

- Prices: [AgriData, Tunisian Ministry of Agriculture](https://catalog.agridata.tn/dataset/suivi-des-prix) (CRDA Sidi Bouzid)
- National price index: [INS, IPC June 2020](https://ins.tn/publication/indice-mensuel-des-prix-la-consommation-familiale-ipc-juin-2020), January 2015 to June 2020
- Weather: [Open-Meteo](https://open-meteo.com/), CC BY 4.0. Downloaded on the first run.

University project for the Data Warehouse course, Université de Sousse.
