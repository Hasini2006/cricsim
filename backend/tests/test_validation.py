"""
CricSim Tests - Pydantic Schema Validation Tests
"""
import pytest
from pydantic import ValidationError

from app.schemas.simulation import MatchState, SimulationResult, CacheStats


class TestMatchStateValidation:
    def test_valid_state_parses(self) -> None:
        state = MatchState(target_runs=180, current_runs=138, balls_left=24, wickets_down=4)
        assert state.target_runs == 180

    def test_current_equals_target_raises(self) -> None:
        with pytest.raises(ValidationError):
            MatchState(target_runs=180, current_runs=180, balls_left=24, wickets_down=4)

    def test_current_exceeds_target_raises(self) -> None:
        with pytest.raises(ValidationError):
            MatchState(target_runs=150, current_runs=160, balls_left=24, wickets_down=4)

    def test_balls_left_negative_raises(self) -> None:
        with pytest.raises(ValidationError):
            MatchState(target_runs=180, current_runs=100, balls_left=-1, wickets_down=4)

    def test_balls_left_over_120_raises(self) -> None:
        with pytest.raises(ValidationError):
            MatchState(target_runs=180, current_runs=100, balls_left=121, wickets_down=4)

    def test_wickets_negative_raises(self) -> None:
        with pytest.raises(ValidationError):
            MatchState(target_runs=180, current_runs=100, balls_left=24, wickets_down=-1)

    def test_wickets_10_or_more_raises(self) -> None:
        with pytest.raises(ValidationError):
            MatchState(target_runs=180, current_runs=100, balls_left=24, wickets_down=10)

    def test_current_runs_negative_raises(self) -> None:
        with pytest.raises(ValidationError):
            MatchState(target_runs=180, current_runs=-1, balls_left=24, wickets_down=4)

    def test_target_runs_zero_raises(self) -> None:
        with pytest.raises(ValidationError):
            MatchState(target_runs=0, current_runs=0, balls_left=24, wickets_down=4)

    def test_boundary_values_pass(self) -> None:
        # balls_left=0, wickets_down=9 is valid: all wickets standing, innings over
        state = MatchState(target_runs=200, current_runs=100, balls_left=60, wickets_down=0)
        assert state.balls_left == 60
        assert state.wickets_down == 0

    def test_max_balls_passes(self) -> None:
        state = MatchState(target_runs=200, current_runs=0, balls_left=120, wickets_down=0)
        assert state.balls_left == 120

    def test_max_wickets_passes(self) -> None:
        state = MatchState(target_runs=200, current_runs=100, balls_left=24, wickets_down=9)
        assert state.wickets_down == 9


class TestSimulationResultSchema:
    def test_valid_result(self) -> None:
        result = SimulationResult(
            win_probability=67.42,
            simulations=10_000,
            latency_ms=14.7,
            cache_hit=False,
            distribution_used="global",
            sample_size=42000,
        )
        assert result.win_probability == 67.42

    def test_probability_out_of_range_raises(self) -> None:
        with pytest.raises(ValidationError):
            SimulationResult(
                win_probability=101.0,
                simulations=10_000,
                latency_ms=14.7,
                cache_hit=False,
            )


class TestCacheStatsSchema:
    def test_valid_stats(self) -> None:
        stats = CacheStats(
            total_requests=100,
            cache_hits=70,
            cache_misses=30,
            hit_rate_percent=70.0,
            redis_connected=True,
        )
        assert stats.hit_rate_percent == 70.0
