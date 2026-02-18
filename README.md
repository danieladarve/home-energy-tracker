# Home Energy Tracker

Real-time home energy monitoring system using an ESP32 with a CT clamp sensor, InfluxDB for time-series storage, and Grafana for visualization.

## Architecture

```
CT Clamp -> ESP32 (WiFi) -> Flask Ingestion -> InfluxDB -> Grafana
```

The ESP32 samples current from a non-invasive CT clamp, calculates RMS power, and POSTs readings every 5 seconds to a Flask service. Data flows into InfluxDB and is visualized in Grafana with real-time dashboards and cost estimates.

## Hardware Required

| Component | Qty |
|-----------|-----|
| ESP32 DevKit V1 | 1 |
| SCT-013-030 CT Clamp (30A, 1V) | 1 |
| 3.5mm audio jack breakout | 1 |
| 10k ohm resistors | 2 |
| 10uF electrolytic capacitor | 1 |
| Breadboard + jumper wires | 1 kit |
| Micro-USB cable + 5V adapter | 1 |

Plus a server (Raspberry Pi 4, old laptop, or cloud VM) to run the backend.

## Quick Start

### 1. Backend (Docker)

```bash
cd energy-backend
cp .env.example .env
# Edit .env with your settings
docker compose up -d
```

Services:
- **Flask ingestion**: http://localhost:5000
- **InfluxDB**: http://localhost:8086
- **Grafana**: http://localhost:3000 (admin/admin)

### 2. Firmware (ESP32)

```bash
cd firmware
# Edit src/main.cpp - set WiFi credentials and server IP
pip install platformio
pio run --target upload
pio device monitor
```

### 3. Test with Simulated Data

```bash
pip install requests
python scripts/simulate_load.py --fast
```

## Development

### Run Tests

```bash
cd energy-backend
pip install -r ingestion/requirements.txt -r tests/requirements-test.txt
pytest --cov --cov-report=term-missing
```

### Wokwi Simulation (No Hardware)

The firmware includes a Wokwi configuration (`firmware/diagram.json`) for testing without physical hardware. Use a potentiometer to simulate the CT clamp's analog output.

## Grafana Dashboard

A pre-configured dashboard is auto-provisioned with:
- Current power gauge (W)
- Current draw gauge (A)
- Daily cost estimate
- Power over time (24h)
- Current over time (24h)
- Daily energy consumption (30d bar chart)
- Hourly cost breakdown

## License

MIT
