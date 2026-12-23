"""Settings shared by the ETL steps."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUTPUT = ROOT / "output"

load_dotenv(ROOT / ".env")

DB = {
    "host": os.getenv("POSTGRES_HOST", "localhost"),
    "port": int(os.getenv("POSTGRES_PORT", "5433")),
    "dbname": os.getenv("POSTGRES_DB", "couffin"),
    "user": os.getenv("POSTGRES_USER", "dwh"),
    "password": os.getenv("POSTGRES_PASSWORD"),
}

PRICE_FILES = ["legumes.csv", "fruits.csv", "poissons.csv", "viandes.csv"]

# The price files only cover Sidi Bouzid
LOCATION = {
    "city": "Sidi Bouzid",
    "governorate": "Sidi Bouzid",
    "latitude": 35.0382,
    "longitude": 9.4849,
}
