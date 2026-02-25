import os
from dotenv import load_dotenv

load_dotenv()

INFLUXDB_URL = os.getenv("INFLUXDB_URL", "http://influxdb:8086")
INFLUXDB_TOKEN = os.environ["INFLUXDB_TOKEN"]  # Required — fail fast if missing
INFLUXDB_ORG = os.getenv("INFLUXDB_ORG", "home")
INFLUXDB_BUCKET = os.getenv("INFLUXDB_BUCKET", "energy")
INGESTION_API_KEY = os.environ["INGESTION_API_KEY"]  # Required — shared secret with ESP32
COST_PER_KWH = float(os.getenv("COST_PER_KWH", "0.28"))
