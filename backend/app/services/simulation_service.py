"""
CricSim Backend - Simulation Service (v2)

Orchestrates the workflow:
  1. Validate input
  2. Generate cache key
  3. Check Redis
  4. Run Monte Carlo simulation (if miss)
  5. Save to Redis
  6. Return result
"""
from __future__ import annotations

import time

from app.cache import redis_client
from app.core.logging import get_logger
from app.schemas.simulation import MatchState, SimulationResult
from app.simulation.engine import get_engine

logger = get_logger(__name__)


async def simulate_match(state: MatchState) -> SimulationResult:
    """Run a T20 win probability simulation with Redis caching."""
    t0 = time.perf_counter()

    # 1. Deterministic cache key
    cache_key = redis_client.build_cache_key(
        target_runs=state.target_runs,
        current_runs=state.current_runs,
        balls_left=state.balls_left,
        wickets_down=state.wickets_down,
        venue=state.venue,
        batting_team=state.batting_team,
    )

    # 2. Check cache
    cached_data = await redis_client.cache_get(cache_key)
    if cached_data:
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        return SimulationResult(
            win_probability=cached_data["win_probability"],
            simulations=cached_data["simulations"],
            latency_ms=elapsed_ms,
            cache_hit=True,
            distribution_used=cached_data["distribution_level"],
            sample_size=cached_data["sample_size"],
        )

    # 3. Cache miss — run CPU-bound engine
    engine = get_engine()
    result = engine.simulate(
        target_runs=state.target_runs,
        current_runs=state.current_runs,
        balls_left=state.balls_left,
        wickets_down=state.wickets_down,
        venue=state.venue,
        batting_team=state.batting_team,
    )

    # 4. Save to cache
    await redis_client.cache_set(
        cache_key,
        {
            "win_probability": result["win_probability"],
            "simulations": result["simulations"],
            "distribution_level": result["distribution_level"],
            "sample_size": result["sample_size"],
        },
    )

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)

    return SimulationResult(
        win_probability=result["win_probability"],
        simulations=result["simulations"],
        latency_ms=elapsed_ms,
        cache_hit=False,
        distribution_used=result["distribution_level"],
        sample_size=result["sample_size"],
    )
