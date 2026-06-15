"""
CricSim Tests - Cache Layer Tests (unit-level, no live Redis required)
"""
from __future__ import annotations

import json
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.cache import redis_client as rc
from app.cache.redis_client import (
    build_cache_key,
    cache_get,
    cache_set,
    get_cache_stats,
)


# ---------------------------------------------------------------------------
# Key generation
# ---------------------------------------------------------------------------

class TestBuildCacheKey:
    def test_deterministic_output(self) -> None:
        k1 = build_cache_key(target_runs=180, current_runs=138, balls_left=24, wickets_down=4)
        k2 = build_cache_key(target_runs=180, current_runs=138, balls_left=24, wickets_down=4)
        assert k1 == k2

    def test_key_contains_all_params(self) -> None:
        key = build_cache_key(target_runs=180, current_runs=138, balls_left=24, wickets_down=4)
        assert "180" in key
        assert "138" in key
        assert "24" in key
        assert "4" in key

    def test_different_inputs_produce_different_keys(self) -> None:
        k1 = build_cache_key(target_runs=180, current_runs=138, balls_left=24, wickets_down=4)
        k2 = build_cache_key(target_runs=181, current_runs=138, balls_left=24, wickets_down=4)
        assert k1 != k2

    def test_key_prefix(self) -> None:
        key = build_cache_key(target_runs=180, current_runs=138, balls_left=24, wickets_down=4)
        assert key.startswith("cricsim:")


# ---------------------------------------------------------------------------
# Cache operations (mock Redis)
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
class TestCacheGet:
    async def test_returns_none_when_redis_unavailable(self) -> None:
        with patch.object(rc, "_redis_client", None):
            result = await cache_get("some_key")
        assert result is None

    async def test_returns_none_on_cache_miss(self) -> None:
        mock_redis = AsyncMock()
        mock_redis.get.return_value = None
        with patch.object(rc, "_redis_client", mock_redis):
            result = await cache_get("missing_key")
        assert result is None

    async def test_returns_dict_on_cache_hit(self) -> None:
        payload = {"win_probability": 67.42, "simulations": 10000}
        mock_redis = AsyncMock()
        mock_redis.get.return_value = json.dumps(payload)
        with patch.object(rc, "_redis_client", mock_redis):
            result = await cache_get("existing_key")
        assert result == payload

    async def test_increments_hit_counter(self) -> None:
        payload = {"win_probability": 50.0, "simulations": 10000}
        mock_redis = AsyncMock()
        mock_redis.get.return_value = json.dumps(payload)
        before = rc._stats["cache_hits"]
        with patch.object(rc, "_redis_client", mock_redis):
            await cache_get("hit_key")
        assert rc._stats["cache_hits"] == before + 1

    async def test_increments_miss_counter(self) -> None:
        mock_redis = AsyncMock()
        mock_redis.get.return_value = None
        before = rc._stats["cache_misses"]
        with patch.object(rc, "_redis_client", mock_redis):
            await cache_get("miss_key")
        assert rc._stats["cache_misses"] == before + 1

    async def test_handles_redis_error_gracefully(self) -> None:
        mock_redis = AsyncMock()
        mock_redis.get.side_effect = Exception("connection refused")
        with patch.object(rc, "_redis_client", mock_redis):
            result = await cache_get("error_key")
        assert result is None


@pytest.mark.asyncio
class TestCacheSet:
    async def test_silently_skips_when_redis_unavailable(self) -> None:
        with patch.object(rc, "_redis_client", None):
            await cache_set("k", {"win_probability": 50.0, "simulations": 10000})

    async def test_calls_redis_set_with_ttl(self) -> None:
        mock_redis = AsyncMock()
        with patch.object(rc, "_redis_client", mock_redis):
            await cache_set("k", {"win_probability": 50.0}, ttl=60)
        mock_redis.set.assert_called_once()
        call_kwargs = mock_redis.set.call_args
        assert call_kwargs[1]["ex"] == 60 or call_kwargs[0][2] == 60

    async def test_handles_set_error_gracefully(self) -> None:
        mock_redis = AsyncMock()
        mock_redis.set.side_effect = Exception("write failed")
        with patch.object(rc, "_redis_client", mock_redis):
            await cache_set("k", {"win_probability": 50.0})


# ---------------------------------------------------------------------------
# Stats
# ---------------------------------------------------------------------------

class TestCacheStats:
    def test_stats_structure(self) -> None:
        stats = get_cache_stats()
        assert "total_requests" in stats
        assert "cache_hits" in stats
        assert "cache_misses" in stats
        assert "hit_rate_percent" in stats
        assert "redis_connected" in stats

    def test_hit_rate_zero_when_no_requests(self) -> None:
        original = dict(rc._stats)
        rc._stats.update({"total_requests": 0, "cache_hits": 0, "cache_misses": 0})
        stats = get_cache_stats()
        assert stats["hit_rate_percent"] == 0.0
        rc._stats.update(original)

    def test_hit_rate_calculation(self) -> None:
        original = dict(rc._stats)
        rc._stats.update({"total_requests": 100, "cache_hits": 70, "cache_misses": 30})
        stats = get_cache_stats()
        assert stats["hit_rate_percent"] == 70.0
        rc._stats.update(original)
