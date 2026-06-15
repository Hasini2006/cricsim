"""
CricSim Backend - API v1 Router
"""
from fastapi import APIRouter

from app.api.v1.endpoints import cache, health, simulate, distributions

api_router = APIRouter()

api_router.include_router(health.router, tags=["health"])
api_router.include_router(simulate.router, tags=["simulation"])
api_router.include_router(cache.router, prefix="/cache", tags=["cache"])
api_router.include_router(distributions.router, tags=["distributions"])
