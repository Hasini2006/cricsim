"""
CricSim Backend - Pydantic Schemas (v2)
"""
from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator


class MatchState(BaseModel):
    """Input schema for a T20 run-chase simulation."""

    target_runs: Annotated[int, Field(ge=1, le=500, description="Target score to chase")]
    current_runs: Annotated[int, Field(ge=0, le=499, description="Runs already scored")]
    balls_left: Annotated[int, Field(ge=0, le=120, description="Balls remaining in the innings")]
    wickets_down: Annotated[int, Field(ge=0, le=9, description="Wickets already lost")]

    # Optional context inputs — improve distribution specificity
    batting_team: str | None = Field(
        default=None,
        description="Batting team name (optional — enables team-specific distributions)",
    )
    venue: str | None = Field(
        default=None,
        description="Venue name (optional — enables venue-specific distributions)",
    )

    @model_validator(mode="after")
    def validate_match_state(self) -> "MatchState":
        if self.current_runs >= self.target_runs:
            raise ValueError(
                f"current_runs ({self.current_runs}) must be less than "
                f"target_runs ({self.target_runs}); the match is already won."
            )
        if self.balls_left == 0 and self.wickets_down < 10:
            raise ValueError(
                "balls_left is 0 with wickets still standing; "
                "the match is already over — batting side has lost on runs."
            )
        return self


DistributionLevel = Literal["global", "venue", "team", "venue+team"]


class SimulationResult(BaseModel):
    """Response schema returned by the simulation endpoint."""

    win_probability: float = Field(
        ..., ge=0.0, le=100.0, description="Win probability as a percentage (0-100)"
    )
    simulations: int = Field(..., description="Number of Monte Carlo simulations run")
    latency_ms: float = Field(..., description="End-to-end request latency in milliseconds")
    cache_hit: bool = Field(..., description="Whether the result was served from Redis cache")
    distribution_used: DistributionLevel = Field(
        ...,
        description="Hierarchy level of probability distribution used (global/venue/team/venue+team)",
    )
    sample_size: int = Field(
        ...,
        description="Total real IPL deliveries backing the chosen distribution",
    )


class CacheStats(BaseModel):
    """Aggregated Redis cache statistics."""

    total_requests: int
    cache_hits: int
    cache_misses: int
    hit_rate_percent: float
    redis_connected: bool


class DistributionSummary(BaseModel):
    """Metadata about loaded probability distributions."""

    version: str
    generated_at: str
    source: str
    total_deliveries: int
    available_venues: list[str]
    available_teams: list[str]
    global_sample_sizes: dict[str, int]
