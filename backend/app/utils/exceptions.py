"""
CricSim Backend - Custom Exception Hierarchy and Global Handlers
"""
from __future__ import annotations

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from pydantic import ValidationError


# ---------------------------------------------------------------------------
# Domain Exceptions
# ---------------------------------------------------------------------------

class CricSimError(Exception):
    """Base exception for all CricSim application errors."""

    status_code: int = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class InvalidMatchState(CricSimError):
    """Raised when the provided match state is logically invalid."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    error_code = "INVALID_MATCH_STATE"


class SimulationError(CricSimError):
    """Raised when the Monte Carlo simulation encounters a fatal error."""

    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    error_code = "SIMULATION_ERROR"


class CacheError(CricSimError):
    """Raised when the Redis cache layer encounters an unrecoverable error."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "CACHE_ERROR"


class ProbabilityDataError(CricSimError):
    """Raised when probability data is missing or malformed."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    error_code = "PROBABILITY_DATA_ERROR"


# ---------------------------------------------------------------------------
# Response Helpers
# ---------------------------------------------------------------------------

def _error_response(status_code: int, error_code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error_code, "detail": message},
    )


# ---------------------------------------------------------------------------
# Global Exception Handlers — register via register_exception_handlers()
# ---------------------------------------------------------------------------

async def cricsim_error_handler(request: Request, exc: CricSimError) -> JSONResponse:
    return _error_response(exc.status_code, exc.error_code, exc.message)


async def pydantic_validation_handler(request: Request, exc: ValidationError) -> JSONResponse:
    errors = [
        {"field": ".".join(str(loc) for loc in e["loc"]), "message": e["msg"]}
        for e in exc.errors()
    ]
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": "VALIDATION_ERROR", "detail": errors},
    )


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return _error_response(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "INTERNAL_ERROR",
        "An unexpected error occurred. Please try again.",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(CricSimError, cricsim_error_handler)  # type: ignore[arg-type]
    app.add_exception_handler(ValidationError, pydantic_validation_handler)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, unhandled_exception_handler)  # type: ignore[arg-type]
