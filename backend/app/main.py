"""
CricSim Backend - FastAPI Application Entry Point
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router as v1_router
from app.cache.redis_client import close_redis, init_redis
from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.simulation.engine import initialise_engine
from app.simulation.provider import initialise_provider, get_provider
from app.utils.exceptions import register_exception_handlers

settings = get_settings()
configure_logging("DEBUG" if settings.DEBUG else "INFO")
logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Lifespan — startup / shutdown hooks
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    logger.info("Starting %s v%s [env=%s]", settings.APP_NAME, settings.APP_VERSION, settings.APP_ENV)

    # Initialise probability provider (loads real IPL data)
    initialise_provider(settings.PROBABILITIES_PATH)

    # Initialise simulation engine with provider
    initialise_engine(
        provider=get_provider(),
        num_simulations=settings.NUM_SIMULATIONS,
    )

    # Connect to Redis (non-fatal if unavailable)
    await init_redis()

    logger.info("Application startup complete.")
    yield

    # Graceful shutdown
    await close_redis()
    logger.info("Application shutdown complete.")


# ---------------------------------------------------------------------------
# Application factory
# ---------------------------------------------------------------------------

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Real-Time IPL Win Probability Engine — Monte Carlo simulation "
            "powered by historical IPL ball-by-ball data."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.ALLOWED_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Global exception handlers
    register_exception_handlers(app)

    # API routes
    app.include_router(v1_router, prefix=settings.API_V1_PREFIX)

    return app


app = create_app()
