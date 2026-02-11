import os
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("INFLUXDB_TOKEN", "test-token")


@pytest.fixture
def mock_influxdb():
    """Mock InfluxDB client and write API."""
    with patch("app.write_api") as mock_write_api:
        mock_write_api.write = MagicMock()
        yield mock_write_api


@pytest.fixture
def client(mock_influxdb):
    """Create Flask test client with mocked InfluxDB."""
    from app import app

    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client
