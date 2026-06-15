"""
CricSim Tests - Monte Carlo Simulation Engine Tests
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.simulation.engine import SimulationEngine
from app.simulation.provider import ProbabilityProvider
from app.utils.exceptions import SimulationError, ProbabilityDataError


SAMPLE_PROBS = {
    "global": {
        "powerplay": {"0": 0.31, "1": 0.35, "2": 0.08, "3": 0.01, "4": 0.15, "6": 0.05, "W": 0.05, "_sample_size": 100},
        "middle":    {"0": 0.28, "1": 0.38, "2": 0.08, "3": 0.01, "4": 0.14, "6": 0.05, "W": 0.06, "_sample_size": 100},
        "death":     {"0": 0.22, "1": 0.29, "2": 0.07, "3": 0.01, "4": 0.16, "6": 0.18, "W": 0.07, "_sample_size": 100},
    },
    "venue": {},
    "team": {},
    "venue_team": {},
    "version": "v1"
}


@pytest.fixture
def prob_file(tmp_path: Path) -> Path:
    p = tmp_path / "probabilities.json"
    p.write_text(json.dumps(SAMPLE_PROBS))
    return p


@pytest.fixture
def engine(prob_file: Path) -> SimulationEngine:
    provider = ProbabilityProvider(prob_file)
    return SimulationEngine(provider=provider, num_simulations=1_000)


class TestEngineInit:
    def test_loads_from_file(self, prob_file: Path) -> None:
        provider = ProbabilityProvider(prob_file)
        eng = SimulationEngine(provider, num_simulations=100)
        assert eng._provider is not None

    def test_fails_when_file_missing(self, tmp_path: Path) -> None:
        with pytest.raises(ProbabilityDataError):
            ProbabilityProvider(tmp_path / "nonexistent.json")

    def test_fails_on_corrupt_json(self, tmp_path: Path) -> None:
        bad = tmp_path / "bad.json"
        bad.write_text("{not valid json{{")
        with pytest.raises(ProbabilityDataError):
            ProbabilityProvider(bad)

    def test_weights_are_normalised(self, engine: SimulationEngine) -> None:
        for phase in ("powerplay", "middle", "death"):
            dist = engine._provider.get(phase)
            total = sum(dist["weights"])
            assert abs(total - 1.0) < 1e-6, f"Phase {phase} weights do not sum to 1.0"


class TestSimulate:
    def test_returns_float_probability(self, engine: SimulationEngine) -> None:
        result = engine.simulate(
            target_runs=180, current_runs=138, balls_left=24, wickets_down=4
        )
        assert isinstance(result["win_probability"], float)

    def test_probability_in_valid_range(self, engine: SimulationEngine) -> None:
        result = engine.simulate(
            target_runs=180, current_runs=138, balls_left=24, wickets_down=4
        )
        assert 0.0 <= result["win_probability"] <= 100.0

    def test_simulation_count_matches(self, engine: SimulationEngine) -> None:
        result = engine.simulate(
            target_runs=180, current_runs=138, balls_left=24, wickets_down=4
        )
        assert result["simulations"] == 1_000

    def test_near_impossible_scenario(self, engine: SimulationEngine) -> None:
        """Need 100 runs off 1 ball — win probability should be ~0."""
        result = engine.simulate(
            target_runs=200, current_runs=100, balls_left=1, wickets_down=9
        )
        assert result["win_probability"] < 5.0

    def test_near_certain_win(self, engine: SimulationEngine) -> None:
        """Need 1 run off 24 balls — should be near 100%."""
        result = engine.simulate(
            target_runs=180, current_runs=179, balls_left=24, wickets_down=0
        )
        assert result["win_probability"] > 95.0

    def test_zero_balls_left(self, engine: SimulationEngine) -> None:
        """With no balls left, score can't increase — probability should be 0."""
        result = engine.simulate(
            target_runs=180, current_runs=100, balls_left=0, wickets_down=4
        )
        assert result["win_probability"] == 0.0

    def test_deterministic_outputs_statistically_stable(self, prob_file: Path) -> None:
        """Run same scenario twice with large N; results should be within 5pp."""
        provider = ProbabilityProvider(prob_file)
        eng = SimulationEngine(provider, num_simulations=5_000)
        r1 = eng.simulate(target_runs=180, current_runs=138, balls_left=24, wickets_down=4)
        r2 = eng.simulate(target_runs=180, current_runs=138, balls_left=24, wickets_down=4)
        assert abs(r1["win_probability"] - r2["win_probability"]) < 5.0

    def test_powerplay_phase(self, engine: SimulationEngine) -> None:
        """Scenario starting in powerplay overs."""
        result = engine.simulate(
            target_runs=180, current_runs=10, balls_left=108, wickets_down=0
        )
        assert 0.0 <= result["win_probability"] <= 100.0

    def test_death_overs_phase(self, engine: SimulationEngine) -> None:
        """Scenario starting in death overs."""
        result = engine.simulate(
            target_runs=180, current_runs=145, balls_left=12, wickets_down=3
        )
        assert 0.0 <= result["win_probability"] <= 100.0
