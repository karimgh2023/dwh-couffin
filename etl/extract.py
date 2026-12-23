"""Extract: read the five sources without changing their content."""
import pandas as pd
import requests
from pygrametl.datasources import SQLSource

from .config import INDEX_FILE, LOCATION, PRICE_FILES, RAW

WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
WEATHER_VARS = [
    "temperature_2m_min", "temperature_2m_max", "temperature_2m_mean",
    "precipitation_sum", "wind_speed_10m_max",
]


def prices():
    """CSV source: the four AgriData price files, stacked."""
    frames = [pd.read_csv(RAW / name, encoding="utf-8").assign(source_file=name)
              for name in PRICE_FILES]
    return pd.concat(frames, ignore_index=True)


def price_index():
    """Excel source: INS consumer price index, sheet as published."""
    return pd.read_excel(RAW / INDEX_FILE, sheet_name="COICOP", header=None)


def calendar():
    """TXT source: Ramadan and Aid periods."""
    return pd.read_csv(RAW / "calendar.txt", sep=";", comment="#",
                       parse_dates=["start", "end"])


def products(connection):
    """Relational source: product reference table."""
    return pd.DataFrame(SQLSource(
        connection=connection,
        query="SELECT raw_name, product_name, category, unit FROM source.products"))


def weather(start, end):
    """API source: daily weather from Open-Meteo, saved so later runs work offline."""
    cache = RAW / "weather_sidi_bouzid.csv"
    if cache.exists():
        saved = pd.read_csv(cache, parse_dates=["time"])
        if saved["time"].min() <= start and saved["time"].max() >= end:
            return saved
    response = requests.get(WEATHER_URL, timeout=60, params={
        "latitude": LOCATION["latitude"],
        "longitude": LOCATION["longitude"],
        "start_date": f"{start:%Y-%m-%d}",
        "end_date": f"{end:%Y-%m-%d}",
        "daily": ",".join(WEATHER_VARS),
        "timezone": "Africa/Tunis",
    })
    response.raise_for_status()
    data = pd.DataFrame(response.json()["daily"])
    data["time"] = pd.to_datetime(data["time"])
    data.to_csv(cache, index=False)
    return data
