"""
CricSim Backend - Redis Cache Layer (v2)

Supports hierarchical cache keys based on what context is provided:
  venue+team:  cricsim:v+t:<venue>:<team>:target_<T>:score_<S>:balls_<B>:wickets_<W>
  venue only:  cricsim:v:<venue>:target_<T>:...
  team only:   cricsim:t:<team>:target_<T>:...
  global:      cricsim:g:target_<T>:...
"""
from __future__ import annotations

import json
from typing import Any

import redis.asyncio as aioredis

from app.core.config import get_settings
from app.core.logging import get_logger
from app.utils.exceptions import CacheError

logger = get_logger(__name__)
settings = get_settings()

# ---------------------------------------------------------------------------
# In-memory hit/miss counters
# ---------------------------------------------------------------------------
_stats: dict[str, int] = {"total_requests": 0, "cache_hits": 0, "cache_misses": 0}

# ---------------------------------------------------------------------------
# Redis client singleton
# ---------------------------------------------------------------------------
_redis_client: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    if _redis_client is None:
        raise CacheError("Redis client not initialised.")
    return _redis_client


async def init_redis() -> None:
    global _redis_client
    try:
        client = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=5,
            socket_timeout=5,
        )
        await client.ping()
        _redis_client = client
        logger.info("Redis connected at %s", settings.redis_url)
    except Exception as exc:
        logger.warning("Redis unavailable (%s). Cache disabled — simulations will still work.", exc)
        _redis_client = None


async def close_redis() -> None:
    global _redis_client
    if _redis_client is not None:
        await _redis_client.aclose()
        _redis_client = None
        logger.info("Redis connection closed.")


# ---------------------------------------------------------------------------
# Key generation
# ---------------------------------------------------------------------------

def build_cache_key(
    *,
    target_runs: int,
    current_runs: int,
    balls_left: int,
    wickets_down: int,
    venue: str | None = None,
    batting_team: str | None = None,
) -> str:
    """
    Build a deterministic, human-readable cache key.

    Key format depends on which optional context was provided:
      venue+team → cricsim:v+t:<venue>:<team>:target_<T>:score_<S>:balls_<B>:wickets_<W>
      venue      → cricsim:v:<venue>:target_<T>:...
      team       → cricsim:t:<team>:target_<T>:...
      global     → cricsim:g:target_<T>:...
    """
    state_suffix = (
        f"target_{target_runs}:score_{current_runs}"
        f":balls_{balls_left}:wickets_{wickets_down}"
    )

    if venue and batting_team:
        # Sanitise separators in venue/team names
        safe_venue = venue.replace(":", "_").replace("|", "_")
        safe_team = batting_team.replace(":", "_").replace("|", "_")
        return f"cricsim:v+t:{safe_venue}:{safe_team}:{state_suffix}"
    if venue:
        safe_venue = venue.replace(":", "_").replace("|", "_")
        return f"cricsim:v:{safe_venue}:{state_suffix}"
    if batting_team:
        safe_team = batting_team.replace(":", "_").replace("|", "_")
        return f"cricsim:t:{safe_team}:{state_suffix}"
    return f"cricsim:g:{state_suffix}"


# ---------------------------------------------------------------------------
# Cache operations
# ---------------------------------------------------------------------------

async def cache_get(key: str) -> dict[str, Any] | None:
    """Return cached result or None on miss / Redis unavailable."""
    _stats["total_requests"] += 1
    if _redis_client is None:
        _stats["cache_misses"] += 1
        return None
    try:
        raw = await _redis_client.get(key)
        if raw is None:
            _stats["cache_misses"] += 1
            return None
        _stats["cache_hits"] += 1
        return json.loads(raw)
    except Exception as exc:
        logger.warning("Redis GET error key=%s: %s", key, exc)
        _stats["cache_misses"] += 1
        return None


async def cache_set(key: str, value: dict[str, Any], ttl: int | None = None) -> None:
    """Persist result to Redis. Silently swallows errors."""
    if _redis_client is None:
        return
    ttl = ttl if ttl is not None else settings.CACHE_TTL_SECONDS
    try:
        await _redis_client.set(key, json.dumps(value), ex=ttl)
    except Exception as exc:
        logger.warning("Redis SET error key=%s: %s", key, exc)


def get_cache_stats() -> dict[str, Any]:
    total = _stats["total_requests"]
    hits = _stats["cache_hits"]
    hit_rate = round((hits / total) * 100, 2) if total > 0 else 0.0
    return {
        "total_requests": total,
        "cache_hits": hits,
        "cache_misses": _stats["cache_misses"],
        "hit_rate_percent": hit_rate,
        "redis_connected": _redis_client is not None,
    }
