"""
CricSim Tests - API Endpoint Tests
"""
import pytest
from httpx import AsyncClient


pytestmark = pytest.mark.asyncio


class TestHealthEndpoint:
    async def test_health_returns_200(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/health")
        assert response.status_code == 200

    async def test_health_contains_status(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/health")
        data = response.json()
        assert "status" in data
        assert data["status"] == "healthy"

    async def test_health_contains_redis_field(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/health")
        data = response.json()
        assert "redis" in data
        assert "distributions_loaded" in data
        assert "distribution_version" in data


class TestSimulateEndpoint:
    async def test_simulate_returns_200(self, client: AsyncClient, valid_match_state: dict) -> None:
        response = await client.post("/api/v1/simulate", json=valid_match_state)
        assert response.status_code == 200

    async def test_simulate_response_schema(self, client: AsyncClient, valid_match_state: dict) -> None:
        response = await client.post("/api/v1/simulate", json=valid_match_state)
        data = response.json()
        assert "win_probability" in data
        assert "simulations" in data
        assert "latency_ms" in data
        assert "cache_hit" in data
        assert "distribution_used" in data
        assert "sample_size" in data

    async def test_win_probability_bounds(self, client: AsyncClient, valid_match_state: dict) -> None:
        response = await client.post("/api/v1/simulate", json=valid_match_state)
        prob = response.json()["win_probability"]
        assert 0.0 <= prob <= 100.0

    async def test_simulation_count(self, client: AsyncClient, valid_match_state: dict) -> None:
        response = await client.post("/api/v1/simulate", json=valid_match_state)
        assert response.json()["simulations"] == 500  # overridden in conftest

    async def test_latency_is_positive(self, client: AsyncClient, valid_match_state: dict) -> None:
        response = await client.post("/api/v1/simulate", json=valid_match_state)
        assert response.json()["latency_ms"] > 0

    async def test_cache_hit_is_bool(self, client: AsyncClient, valid_match_state: dict) -> None:
        response = await client.post("/api/v1/simulate", json=valid_match_state)
        assert isinstance(response.json()["cache_hit"], bool)

    async def test_missing_required_field_returns_422(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/simulate", json={"target_runs": 180})
        assert response.status_code == 422

    async def test_empty_body_returns_422(self, client: AsyncClient) -> None:
        response = await client.post("/api/v1/simulate", json={})
        assert response.status_code == 422

    async def test_current_runs_equals_target_returns_422(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/simulate",
            json={"target_runs": 180, "current_runs": 180, "balls_left": 12, "wickets_down": 3},
        )
        assert response.status_code == 422

    async def test_current_runs_exceeds_target_returns_422(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/simulate",
            json={"target_runs": 150, "current_runs": 160, "balls_left": 12, "wickets_down": 3},
        )
        assert response.status_code == 422

    async def test_wickets_out_of_range_returns_422(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/simulate",
            json={"target_runs": 180, "current_runs": 100, "balls_left": 30, "wickets_down": 10},
        )
        assert response.status_code == 422

    async def test_balls_left_out_of_range_returns_422(self, client: AsyncClient) -> None:
        response = await client.post(
            "/api/v1/simulate",
            json={"target_runs": 180, "current_runs": 100, "balls_left": 130, "wickets_down": 3},
        )
        assert response.status_code == 422


class TestCacheStatsEndpoint:
    async def test_cache_stats_returns_200(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/cache/stats")
        assert response.status_code == 200

    async def test_cache_stats_schema(self, client: AsyncClient) -> None:
        response = await client.get("/api/v1/cache/stats")
        data = response.json()
        assert "total_requests" in data
        assert "cache_hits" in data
        assert "cache_misses" in data
        assert "hit_rate_percent" in data
        assert "redis_connected" in data
