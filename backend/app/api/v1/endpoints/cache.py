"""
CricSim Backend - Cache Statistics Endpoint
"""
from fastapi import APIRouter

from app.cache.redis_client import get_cache_stats
from app.schemas.simulation import CacheStats

router = APIRouter()


@router.get(
    "/stats",
    response_model=CacheStats,
    summary="Cache Statistics",
    description="Returns aggregated Redis cache hit/miss statistics for the current process.",
    tags=["Infrastructure"],
)
async def cache_statistics() -> CacheStats:
    stats = get_cache_stats()
    return CacheStats(**stats)
