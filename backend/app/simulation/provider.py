"""
CricSim Backend - ProbabilityProvider

Loads the 4-level distribution hierarchy from probabilities.json at startup.
Serves the most specific available distribution for any (venue, team, phase)
combination, with automatic fallback.

Fallback chain:
    venue+team  →  venue  →  team  →  global
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import TypedDict

from app.core.logging import get_logger
from app.utils.exceptions import ProbabilityDataError

logger = get_logger(__name__)

PHASES = ("powerplay", "middle", "death")
OUTCOMES = ["0", "1", "2", "3", "4", "6", "W"]

MIN_SAMPLE_SIZE = 500  # must match preprocess.py


class ResolvedDistribution(TypedDict):
    """What the engine receives for a single phase."""
    outcomes: list[str]
    weights: list[float]
    sample_size: int
    level: str  # "global" | "venue" | "team" | "venue+team"


class ProbabilityProvider:
    """
    Thread-safe (read-only after init) provider of IPL probability distributions.

    Usage:
        provider = ProbabilityProvider(path)
        dist, level, n = provider.get("powerplay", venue="Wankhede Stadium", team="Mumbai Indians")
    """

    def __init__(self, path: Path | str) -> None:
        self._path = Path(path)
        self._data: dict = {}
        self._load()

    # ------------------------------------------------------------------
    # Initialisation
    # ------------------------------------------------------------------

    def _load(self) -> None:
        if not self._path.exists():
            raise ProbabilityDataError(
                f"Probability file not found: {self._path}. "
                "Run scripts/preprocess.py first."
            )
        try:
            with self._path.open() as fh:
                self._data = json.load(fh)
        except json.JSONDecodeError as exc:
            raise ProbabilityDataError(f"Malformed probabilities.json: {exc}") from exc

        # Validate required levels exist
        for level in ("global", "venue", "team", "venue_team"):
            if level not in self._data:
                raise ProbabilityDataError(
                    f"probabilities.json is missing '{level}' level. "
                    "Re-run scripts/preprocess.py."
                )

        # Validate global distributions
        for phase in PHASES:
            if phase not in self._data["global"]:
                raise ProbabilityDataError(
                    f"Global distribution missing phase '{phase}'."
                )

        logger.info(
            "ProbabilityProvider loaded: %d venues, %d teams, %d venue×team combinations",
            len(self._data.get("available_venues", [])),
            len(self._data.get("available_teams", [])),
            len(self._data.get("venue_team", {})),
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def available_venues(self) -> list[str]:
        return self._data.get("available_venues", [])

    @property
    def available_teams(self) -> list[str]:
        return self._data.get("available_teams", [])

    @property
    def metadata(self) -> dict:
        return {
            "version": self._data.get("version", "unknown"),
            "generated_at": self._data.get("generated_at", "unknown"),
            "source": self._data.get("source", "unknown"),
            "total_deliveries": self._data.get("total_deliveries", 0),
            "available_venues": self.available_venues,
            "available_teams": self.available_teams,
            "global_sample_sizes": {
                phase: self._data["global"][phase].get("_sample_size", 0)
                for phase in PHASES
            },
        }

    def get(
        self,
        phase: str,
        *,
        venue: str | None = None,
        team: str | None = None,
    ) -> ResolvedDistribution:
        """
        Return the best available distribution for the given phase + context.

        Resolution order:
          1. venue+team  (if both provided and data is available)
          2. venue       (if venue provided and data is available)
          3. team        (if team provided and data is available)
          4. global      (always available)
        """
        # Level 1: venue + team
        if venue and team:
            key = f"{venue}||{team}"
            vt_entry = self._data.get("venue_team", {}).get(key, {})
            phase_data = vt_entry.get(phase)
            if phase_data:
                return self._to_resolved(phase_data, "venue+team")

        # Level 2: venue only
        if venue:
            v_entry = self._data.get("venue", {}).get(venue, {})
            phase_data = v_entry.get(phase)
            if phase_data:
                return self._to_resolved(phase_data, "venue")

        # Level 3: team only
        if team:
            t_entry = self._data.get("team", {}).get(team, {})
            phase_data = t_entry.get(phase)
            if phase_data:
                return self._to_resolved(phase_data, "team")

        # Level 4: global fallback
        global_data = self._data["global"][phase]
        return self._to_resolved(global_data, "global")

    def resolve_level(
        self,
        *,
        venue: str | None = None,
        team: str | None = None,
    ) -> str:
        """
        Determine which distribution level will be used across all phases.
        Returns the highest level available for the powerplay phase
        (representative of what the simulation will use most).
        """
        if venue and team:
            key = f"{venue}||{team}"
            vt = self._data.get("venue_team", {}).get(key, {})
            if vt.get("powerplay"):
                return "venue+team"
        if venue:
            v = self._data.get("venue", {}).get(venue, {})
            if v.get("powerplay"):
                return "venue"
        if team:
            t = self._data.get("team", {}).get(team, {})
            if t.get("powerplay"):
                return "team"
        return "global"

    def total_sample_size(
        self,
        *,
        venue: str | None = None,
        team: str | None = None,
    ) -> int:
        """Return total ball count across all phases for the resolved level."""
        level = self.resolve_level(venue=venue, team=team)
        sizes = []
        for phase in PHASES:
            d = self.get(phase, venue=venue, team=team)
            sizes.append(d["sample_size"])
        return sum(sizes)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_resolved(phase_data: dict, level: str) -> ResolvedDistribution:
        outcomes = []
        weights = []
        for outcome in OUTCOMES:
            val = phase_data.get(outcome, 0.0)
            outcomes.append(outcome)
            weights.append(float(val))

        # Re-normalise to guard against floating-point drift
        total = sum(weights)
        if total <= 0:
            raise ProbabilityDataError(f"Zero-weight distribution at level={level}")
        weights = [w / total for w in weights]

        return ResolvedDistribution(
            outcomes=outcomes,
            weights=weights,
            sample_size=int(phase_data.get("_sample_size", 0)),
            level=level,
        )


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_provider_instance: ProbabilityProvider | None = None


def get_provider() -> ProbabilityProvider:
    if _provider_instance is None:
        raise ProbabilityDataError("ProbabilityProvider has not been initialised.")
    return _provider_instance


def initialise_provider(path: Path | str) -> None:
    global _provider_instance
    _provider_instance = ProbabilityProvider(path)
    logger.info("ProbabilityProvider ready. Path=%s", path)
