"""Simulate a day of energy readings for testing dashboards.

Usage:
    python scripts/simulate_load.py [--url URL] [--voltage VOLTAGE] [--fast]

Options:
    --url       Flask endpoint URL (default: http://localhost:5000/api/reading)
    --voltage   Mains voltage (default: 230)
    --fast      Fast mode - no delay between requests
"""

import argparse
import math
import random
import sys
import time

import requests

BASE_LOAD = 300  # watts baseline


def simulate_reading(hour, minute, voltage):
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


def main():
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
        "--fast",
        action="store_true",
        help="Fast mode - minimal delay between requests",
    )
    args = parser.parse_args()

    total_readings = 0
    errors = 0

    print(f"Simulating 24h of readings -> {args.url}")
    print(f"Voltage: {args.voltage}V | Fast mode: {args.fast}")
    print("-" * 50)

    for hour in range(24):
        for minute in range(0, 60, 5):
            reading = simulate_reading(hour, minute, args.voltage)

            try:
                resp = requests.post(args.url, json=reading, timeout=5)
                if resp.status_code == 200:
                    total_readings += 1
                else:
                    errors += 1
                    print(f"  [{hour:02d}:{minute:02d}] HTTP {resp.status_code}")
            except requests.RequestException as e:
                errors += 1
                print(f"  [{hour:02d}:{minute:02d}] Error: {e}")

            if not args.fast:
                time.sleep(0.05)

        print(f"  Hour {hour:02d} complete ({total_readings} readings)")

    print("-" * 50)
    print(f"Done: {total_readings} readings sent, {errors} errors")
    return 0 if errors == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
