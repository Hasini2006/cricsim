from fastapi import APIRouter

from app.schemas.simulation import DistributionSummary
from app.simulation.provider import get_provider

router = APIRouter()


@router.get(
    "/distributions",
    response_model=DistributionSummary,
    summary="Get probability distribution metadata",
    description="Returns metadata about the loaded IPL probability distributions, including available venues, teams, and sample sizes.",
)
async def get_distributions() -> dict:
    """Return metadata about the currently loaded probability distributions."""
    provider = get_provider()
    return provider.metadata
