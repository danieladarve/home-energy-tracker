# Home Energy Tracker

Real-time home energy monitoring system using an ESP32 with a CT clamp sensor, InfluxDB for time-series storage, and Grafana for visualization.

## Architecture

```
CT Clamp -> ESP32 (WiFi) -> Flask Ingestion (gunicorn) -> InfluxDB -> Grafana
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
# Generate secrets and edit .env:
#   openssl rand -hex 32  (for each token/password)
docker compose up -d
```

Services:
- **Flask ingestion**: http://localhost:5000 (API key required)
- **InfluxDB**: http://localhost:8086
- **Grafana**: http://localhost:3000 (password set in .env)

### 2. Firmware (ESP32)

```bash
cd firmware
cp src/credentials.h.example src/credentials.h
# Edit src/credentials.h - set WiFi credentials, server IP, and API key
pip install platformio
pio run --target upload
pio device monitor
```

### 3. Test with Simulated Data

```bash
pip install requests
python scripts/simulate_load.py --api-key YOUR_INGESTION_API_KEY --fast
```

## Development

### Run Tests

```bash
cd energy-backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r ingestion/requirements.txt -r tests/requirements-test.txt
pytest --cov --cov-report=term-missing
```

### Wokwi Simulation (No Hardware)

The firmware includes a Wokwi configuration (`firmware/diagram.json`) for testing without physical hardware. Use a potentiometer to simulate the CT clamp's analog output.

1. Install the [Wokwi VS Code extension](https://marketplace.visualstudio.com/items?itemName=wokwi.wokwi-vscode)
2. Open the `firmware/` directory
3. Build with PlatformIO, then run the Wokwi simulation

## Grafana Dashboard

A pre-configured dashboard is auto-provisioned with:
- Current power gauge (W)
- Current draw gauge (A)
- Daily cost estimate
- Power over time (24h)
- Current over time (24h)
- Daily energy consumption (30d bar chart)
- Hourly cost breakdown

## Security

- All passwords and tokens stored in `.env` (gitignored), never in source
- Firmware WiFi/API credentials in `firmware/src/credentials.h` (gitignored)
- API key authentication on ingestion endpoint via `X-Api-Key` header
- Docker containers run as non-root user
- Gunicorn as production WSGI server
- Input validation with bounds checking on all sensor values
- Docker network isolation between services

## Project Structure

```
home-energy-tracker/
├── firmware/                       # ESP32 PlatformIO project
│   ├── src/main.cpp               # Firmware: ADC sampling + WiFi POST
│   ├── src/credentials.h.example  # Credential template (copy to credentials.h)
│   ├── platformio.ini             # Build configuration
│   ├── diagram.json               # Wokwi simulation wiring
│   └── wokwi.toml                 # Wokwi config
├── energy-backend/                 # Docker-based backend
│   ├── docker-compose.yml         # InfluxDB + Grafana + Ingestion
│   ├── .env.example               # Environment template
│   ├── ingestion/                 # Flask ingestion service
│   │   ├── app.py                 # API endpoints (factory pattern)
│   │   ├── config.py              # Environment config
│   │   ├── Dockerfile             # Non-root, gunicorn
│   │   └── requirements.txt
│   ├── grafana/                   # Grafana provisioning
│   │   ├── dashboards/            # Pre-built dashboard JSON
│   │   └── provisioning/          # Datasource + dashboard config
│   └── tests/                     # pytest test suite (24 tests, 95% coverage)
├── scripts/
│   └── simulate_load.py           # Load simulation for testing
└── home-energy-tracker.md         # Detailed build specification
```

## License

MIT
