"""Simulate a day of energy readings for testing dashboards.

Usage:
    python scripts/simulate_load.py [--url URL] [--voltage VOLTAGE] [--api-key KEY] [--fast]

Options:
    --url       Flask endpoint URL (default: http://localhost:5000/api/reading)
    --voltage   Mains voltage (default: 230)
    --api-key   API key for authentication (required)
    --fast      Fast mode - no delay between requests
"""

import argparse
import logging
import math
import random
import sys
import time

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(message)s",
)
logger = logging.getLogger(__name__)

BASE_LOAD: float = 300.0  # watts baseline


def simulate_reading(hour: int, minute: int, voltage: float) -> dict[str, float]:
    """Generate a realistic power reading for a given time of day."""
    # Simulate typical daily pattern: peak morning (7-9) and evening (17-21)
    time_factor = 1.0 + 0.5 * math.sin((hour - 6) * math.pi / 12)

    # Random spikes (appliance turning on)
    spike = random.uniform(0, 500) if random.random() > 0.8 else 0

    # Overnight baseline is lower
    if 0 <= hour < 6:
        time_factor *= 0.5

    watts = BASE_LOAD * time_factor + spike
    amps = watts / voltage

    return {
        "amps": round(amps, 2),
        "watts": round(watts, 1),
        "voltage": voltage,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Simulate energy readings")
    parser.add_argument(
        "--url",
        default="http://localhost:5000/api/reading",
        help="Flask endpoint URL",
    )
    parser.add_argument(
        "--voltage",
        type=float,
        default=230.0,
        help="Mains voltage",
    )
    parser.add_argument(
        "--api-key",
        required=True,
        help="API key for authentication",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Fast mode - minimal delay between requests",
    )
    args = parser.parse_args()

    headers = {"X-Api-Key": args.api_key}
    total_readings = 0
    errors = 0

    logger.info("Simulating 24h of readings -> %s", args.url)
    logger.info("Voltage: %sV | Fast mode: %s", args.voltage, args.fast)

    for hour in range(24):
        for minute in range(0, 60, 5):
            reading = simulate_reading(hour, minute, args.voltage)

            try:
                resp = requests.post(
                    args.url, json=reading, headers=headers, timeout=5
                )
                if resp.status_code == 200:
                    total_readings += 1
                else:
                    errors += 1
                    logger.warning(
                        "[%02d:%02d] HTTP %d", hour, minute, resp.status_code
                    )
            except requests.RequestException as e:
                errors += 1
                logger.error("[%02d:%02d] Error: %s", hour, minute, e)

            if not args.fast:
                time.sleep(0.05)

        logger.info("Hour %02d complete (%d readings)", hour, total_readings)

    logger.info("Done: %d readings sent, %d errors", total_readings, errors)
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
