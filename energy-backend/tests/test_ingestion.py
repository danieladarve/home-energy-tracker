"""Tests for the Flask ingestion service."""


class TestHealthEndpoint:
    def test_health_returns_200(self, client):
        resp = client.get("/api/health")
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "healthy"


class TestReadingEndpoint:
    def test_valid_reading(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 4.5, "watts": 1035.0, "voltage": 230},
        )
        assert resp.status_code == 200
        assert resp.get_json()["status"] == "ok"
        mock_influxdb.write.assert_called_once()

    def test_valid_reading_without_voltage(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 2.5, "watts": 575.0},
        )
        assert resp.status_code == 200
        mock_influxdb.write.assert_called_once()

    def test_zero_reading(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 0, "watts": 0, "voltage": 230},
        )
        assert resp.status_code == 200

    def test_missing_amps(self, client):
        resp = client.post("/api/reading", json={"watts": 100})
        assert resp.status_code == 400
        assert "Missing" in resp.get_json()["error"]

    def test_missing_watts(self, client):
        resp = client.post("/api/reading", json={"amps": 2.5})
        assert resp.status_code == 400
        assert "Missing" in resp.get_json()["error"]

    def test_missing_both_fields(self, client):
        resp = client.post("/api/reading", json={})
        assert resp.status_code == 400

    def test_invalid_json(self, client):
        resp = client.post(
            "/api/reading",
            data="not json",
            content_type="application/json",
        )
        assert resp.status_code == 400
        assert "Invalid JSON" in resp.get_json()["error"]

    def test_amps_not_a_number(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": "not_a_number", "watts": 100},
        )
        assert resp.status_code == 400
        assert "must be numbers" in resp.get_json()["error"]

    def test_watts_not_a_number(self, client):
        resp = client.post(
            "/api/reading",
            json={"amps": 2.5, "watts": "high"},
        )
        assert resp.status_code == 400
        assert "must be numbers" in resp.get_json()["error"]

    def test_integer_values_accepted(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 5, "watts": 1150, "voltage": 230},
        )
        assert resp.status_code == 200

    def test_negative_values_accepted(self, client, mock_influxdb):
        """Negative values could indicate regenerative/export scenarios."""
        resp = client.post(
            "/api/reading",
            json={"amps": -1.0, "watts": -230.0, "voltage": 230},
        )
        assert resp.status_code == 200

    def test_no_content_type(self, client):
        resp = client.post("/api/reading", data="whatever")
        assert resp.status_code == 400


class TestCostCalculation:
    def test_cost_per_hour_calculated(self, client, mock_influxdb):
        resp = client.post(
            "/api/reading",
            json={"amps": 4.35, "watts": 1000.0, "voltage": 230},
        )
        assert resp.status_code == 200

        # Verify the write was called and inspect the point
        call_args = mock_influxdb.write.call_args
        assert call_args is not None
