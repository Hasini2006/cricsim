"""
CricSim Backend - Health Check Endpoint
"""
from fastapi import APIRouter
from fastapi.responses import JSONResponse

from app.cache import redis_client
from app.simulation.provider import get_provider
from app.utils.exceptions import ProbabilityDataError

router = APIRouter()


@router.get(
    "/health",
    summary="Health Check",
    description="Returns service health, Redis connectivity, and distribution status.",
    tags=["Infrastructure"],
)
async def health_check() -> JSONResponse:
    stats = redis_client.get_cache_stats()

    try:
        provider = get_provider()
        dist_loaded = True
        dist_version = provider.metadata.get("version", "unknown")
    except (ProbabilityDataError, Exception):
        dist_loaded = False
        dist_version = "none"

    return JSONResponse(
        content={
            "status": "healthy",
            "redis": "connected" if stats.get("redis_connected") else "disconnected",
            "distributions_loaded": dist_loaded,
            "distribution_version": dist_version,
        }
    )
