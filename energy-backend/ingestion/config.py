import os

from dotenv import load_dotenv

load_dotenv()

INFLUXDB_URL: str = os.getenv("INFLUXDB_URL", "http://influxdb:8086")
INFLUXDB_TOKEN: str = os.environ["INFLUXDB_TOKEN"]  # Required — fail fast if missing
INFLUXDB_ORG: str = os.getenv("INFLUXDB_ORG", "home")
INFLUXDB_BUCKET: str = os.getenv("INFLUXDB_BUCKET", "energy")
INGESTION_API_KEY: str = os.environ["INGESTION_API_KEY"]  # Required — shared secret with ESP32

DEFAULT_VOLTAGE: float = 230.0

try:
    COST_PER_KWH: float = float(os.getenv("COST_PER_KWH", "0.28"))
except ValueError:
    raise ValueError("COST_PER_KWH must be a numeric value (e.g. 0.28)")
