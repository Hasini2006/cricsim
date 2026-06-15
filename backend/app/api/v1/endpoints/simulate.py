"""
CricSim Backend - Simulation Endpoint
"""
from fastapi import APIRouter, Depends

from app.schemas.simulation import MatchState, SimulationResult
from app.services.simulation_service import simulate_match

router = APIRouter()


@router.post(
    "/simulate",
    response_model=SimulationResult,
    summary="Run Win Probability Simulation",
    description=(
        "Accepts the current match state and returns the win probability "
        "for the batting team computed via 10 000 Monte Carlo simulations. "
        "Results are cached in Redis for 60 seconds using a deterministic key."
    ),
    tags=["Simulation"],
)
async def simulate(state: MatchState) -> SimulationResult:
    return await simulate_match(state)
