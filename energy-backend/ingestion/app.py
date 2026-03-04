import hmac
import logging
import math
from datetime import datetime, timezone
from functools import wraps
from typing import Any

from flask import Flask, Response, jsonify, request
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

MAX_AMPS: float = 200.0
MAX_WATTS: float = 50000.0
MIN_VOLTAGE: float = 80.0
MAX_VOLTAGE: float = 480.0


def create_app() -> Flask:
    """Application factory for Flask."""
    application = Flask(__name__)

    client = InfluxDBClient(
        url=config.INFLUXDB_URL,
        token=config.INFLUXDB_TOKEN,
        org=config.INFLUXDB_ORG,
    )
    application.influx_write_api = client.write_api(write_options=SYNCHRONOUS)

    def require_api_key(f: Any) -> Any:
        @wraps(f)
        def decorated(*args: Any, **kwargs: Any) -> Response:
            key = request.headers.get("X-Api-Key", "")
            if not hmac.compare_digest(key, config.INGESTION_API_KEY):
                return jsonify({"error": "Unauthorized"}), 401
            return f(*args, **kwargs)
        return decorated

    def _is_valid_number(value: Any, min_val: float, max_val: float) -> bool:
        if not isinstance(value, (int, float)):
            return False
        return not math.isnan(value) and not math.isinf(value) and min_val <= value <= max_val

    @application.route("/api/reading", methods=["POST"])
    @require_api_key
    def receive_reading() -> Response:
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Invalid JSON"}), 400

        amps = data.get("amps")
        watts = data.get("watts")
        voltage = data.get("voltage")

        if amps is None or watts is None:
            return jsonify({"error": "Missing amps or watts"}), 400

        if not isinstance(amps, (int, float)) or not isinstance(watts, (int, float)):
            return jsonify({"error": "amps and watts must be numbers"}), 400

        if not _is_valid_number(amps, -MAX_AMPS, MAX_AMPS):
            return jsonify({"error": f"amps out of range (-{MAX_AMPS} to {MAX_AMPS})"}), 400

        if not _is_valid_number(watts, -MAX_WATTS, MAX_WATTS):
            return jsonify({"error": f"watts out of range (-{MAX_WATTS} to {MAX_WATTS})"}), 400

        if voltage is not None:
            if not isinstance(voltage, (int, float)):
                return jsonify({"error": "voltage must be a number"}), 400
            if not _is_valid_number(voltage, MIN_VOLTAGE, MAX_VOLTAGE):
                return jsonify({"error": f"voltage out of range ({MIN_VOLTAGE} to {MAX_VOLTAGE})"}), 400

        resolved_voltage = float(voltage) if voltage else config.DEFAULT_VOLTAGE

        point = (
            Point("power")
            .field("amps", float(amps))
            .field("watts", float(watts))
            .field("voltage", resolved_voltage)
            .field("cost_per_hour", float(watts) / 1000.0 * config.COST_PER_KWH)
            .time(datetime.now(timezone.utc))
        )

        try:
            application.influx_write_api.write(bucket=config.INFLUXDB_BUCKET, record=point)
        except Exception as exc:
            logger.error("InfluxDB write failed: %s", exc)
            return jsonify({"error": "Failed to store reading"}), 503

        return jsonify({"status": "ok"}), 200

    @application.route("/api/health", methods=["GET"])
    def health() -> Response:
        return jsonify({"status": "healthy"}), 200

    return application


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
