import hmac
from functools import wraps
from datetime import datetime, timezone

from flask import Flask, request, jsonify
from influxdb_client import InfluxDBClient, Point
from influxdb_client.client.write_api import SYNCHRONOUS

import config

app = Flask(__name__)

client = InfluxDBClient(
    url=config.INFLUXDB_URL,
    token=config.INFLUXDB_TOKEN,
    org=config.INFLUXDB_ORG,
)
write_api = client.write_api(write_options=SYNCHRONOUS)


def require_api_key(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        key = request.headers.get("X-Api-Key", "")
        if not hmac.compare_digest(key, config.INGESTION_API_KEY):
            return jsonify({"error": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated


@app.route("/api/reading", methods=["POST"])
@require_api_key
def receive_reading():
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

    point = (
        Point("power")
        .field("amps", float(amps))
        .field("watts", float(watts))
        .field("voltage", float(voltage or 230))
        .field("cost_per_hour", float(watts) / 1000.0 * config.COST_PER_KWH)
        .time(datetime.now(timezone.utc))
    )

    write_api.write(bucket=config.INFLUXDB_BUCKET, record=point)
    return jsonify({"status": "ok"}), 200


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "healthy"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
