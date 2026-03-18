import os
from unittest.mock import MagicMock, patch

import pytest

# Set required env vars before importing app
os.environ.setdefault("INFLUXDB_TOKEN", "test-token")
os.environ.setdefault("INGESTION_API_KEY", "test-api-key")

API_KEY = "test-api-key"


@pytest.fixture
def mock_influxdb():
    """Mock InfluxDB client and write API."""
    with patch("app.InfluxDBClient") as mock_client_cls:
        mock_write_api = MagicMock()
        mock_client_cls.return_value.write_api.return_value = mock_write_api
        yield mock_write_api


@pytest.fixture
def client(mock_influxdb):
    """Create Flask test client with mocked InfluxDB."""
    from app import create_app

    application = create_app()
    application.config["TESTING"] = True
    application.influx_write_api = mock_influxdb
    with application.test_client() as test_client:
        yield test_client
