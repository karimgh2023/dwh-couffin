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

# INS index: row title in the file -> category in the warehouse
INDEX_FILE = "ipc_ins_2015_2020.xls"
INDEX_GROUPS = {
    "Produits alimentaires": ("all_food", "Ensemble alimentation"),
    "Viandes": ("meat", "Viandes"),
    "Poissons": ("fish", "Poissons"),
    "Fruits": ("fruit", "Fruits"),
    "Légumes": ("vegetable", "Légumes"),
}

# The price files only cover Sidi Bouzid
LOCATION = {
    "city": "Sidi Bouzid",
    "governorate": "Sidi Bouzid",
    "latitude": 35.0382,
    "longitude": 9.4849,
}
