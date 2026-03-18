"""Tests for the Flask ingestion service."""

import pytest

API_KEY = "test-api-key"
HEADERS = {"X-Api-Key": API_KEY}


@pytest.mark.unit
class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "healthy"


@pytest.mark.unit
class TestAuthentication:
    def test_missing_api_key_returns_401(self, client):
        resp = client.post("/api/reading", json={"amps": 1, "watts": 230})
        assert resp.status_code == 401
        assert "Unauthorized" in resp.get_json()["error"]

    def test_wrong_api_key_returns_401(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": 1, "watts": 230},
            headers={"X-Api-Key": "wrong-key"},
        )
        assert resp.status_code == 401

    def test_valid_api_key_succeeds(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 1.0, "watts": 230.0, "voltage": 230},
            headers=HEADERS,
        )
        assert resp.status_code == 200


@pytest.mark.unit
class TestReadingEndpoint:
    def test_valid_reading(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 4.5, "watts": 1035.0, "voltage": 230},
            headers=HEADERS,
        )
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "ok"
        mock_influxdb.write.assert_called_once()

    def test_valid_reading_without_voltage(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 2.5, "watts": 575.0},
            headers=HEADERS,
        )
        assert resp.status_code == 200
        mock_influxdb.write.assert_called_once()

    def test_zero_reading(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 0, "watts": 0, "voltage": 230},
            headers=HEADERS,
        )
        assert resp.status_code == 200

    def test_missing_amps(self, client):
        resp = client.post(
            "/api/reading", json={"watts": 100}, headers=HEADERS
        )
        assert resp.status_code == 400
        assert "Missing" in resp.get_json()["error"]

    def test_missing_watts(self, client):
        resp = client.post(
            "/api/reading", json={"amps": 2.5}, headers=HEADERS
        )
        assert resp.status_code == 400
        assert "Missing" in resp.get_json()["error"]

    def test_missing_both_fields(self, client):
        resp = client.post("/api/reading", json={}, headers=HEADERS)
        assert resp.status_code == 400

    def test_invalid_json(self, client):
        resp = client.post(
            "/api/reading",
            data="not json",
            content_type="application/json",
            headers=HEADERS,
        )
        assert resp.status_code == 400
        assert "Invalid JSON" in resp.get_json()["error"]

    def test_amps_not_a_number(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": "not_a_number", "watts": 100},
            headers=HEADERS,
        )
        assert resp.status_code == 400
        assert "must be numbers" in resp.get_json()["error"]

    def test_watts_not_a_number(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": 2.5, "watts": "high"},
            headers=HEADERS,
        )
        assert resp.status_code == 400
        assert "must be numbers" in resp.get_json()["error"]

    def test_integer_values_accepted(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 5, "watts": 1150, "voltage": 230},
            headers=HEADERS,
        )
        assert resp.status_code == 200

    def test_negative_values_accepted(self, client, mock_influxdb):
        """Negative values indicate regenerative/export scenarios."""
        resp = client.post(
            "/api/reading",
            json={"amps": -1.0, "watts": -230.0, "voltage": 230},
            headers=HEADERS,
        )
        assert resp.status_code == 200

    def test_no_content_type(self, client):
        resp = client.post("/api/reading", data="whatever", headers=HEADERS)
        assert resp.status_code == 400


@pytest.mark.unit
class TestInputValidation:
    def test_amps_out_of_range(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": 300.0, "watts": 100.0},
            headers=HEADERS,
        )
        assert resp.status_code == 400
        assert "out of range" in resp.get_json()["error"]

    def test_watts_out_of_range(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": 1.0, "watts": 60000.0},
            headers=HEADERS,
        )
        assert resp.status_code == 400
        assert "out of range" in resp.get_json()["error"]

    def test_voltage_not_a_number(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": 1.0, "watts": 230.0, "voltage": "high"},
            headers=HEADERS,
        )
        assert resp.status_code == 400
        assert "voltage must be a number" in resp.get_json()["error"]

    def test_voltage_out_of_range(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": 1.0, "watts": 230.0, "voltage": 10.0},
            headers=HEADERS,
        )
        assert resp.status_code == 400
        assert "voltage out of range" in resp.get_json()["error"]

    def test_nan_amps_rejected(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": float("nan"), "watts": 100.0},
            headers=HEADERS,
        )
        assert resp.status_code == 400

    def test_inf_watts_rejected(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": 1.0, "watts": float("inf")},
            headers=HEADERS,
        )
        assert resp.status_code == 400


@pytest.mark.unit
class TestCostCalculation:
    def test_cost_per_hour_calculated(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 4.35, "watts": 1000.0, "voltage": 230},
            headers=HEADERS,
        )
        assert resp.status_code == 200

        call_args = mock_influxdb.write.call_args
        assert call_args is not None


@pytest.mark.unit
class TestErrorHandling:
    def test_influxdb_write_failure_returns_503(self, client, mock_influxdb):
        mock_influxdb.write.side_effect = Exception("connection refused")
        resp = client.post(
            "/api/reading",
            json={"amps": 1.0, "watts": 230.0, "voltage": 230},
            headers=HEADERS,
        )
        assert resp.status_code == 503
        assert "Failed to store reading" in resp.get_json()["error"]
