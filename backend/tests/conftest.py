"""
CricSim Tests - Pytest Configuration and Shared Fixtures
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

# Ensure backend root is importable
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Override Redis to localhost for tests (can also be set via env)
os.environ.setdefault("REDIS_HOST", "localhost")
os.environ.setdefault("REDIS_PORT", "6379")
os.environ.setdefault("NUM_SIMULATIONS", "500")  # Fast for tests


@pytest.fixture(scope="session")
def sample_probabilities_path(tmp_path_factory) -> Path:
    """Write a minimal probabilities.json to a temp directory."""
    tmp = tmp_path_factory.mktemp("data")
    probs = {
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
    p = tmp / "probabilities.json"
    p.write_text(json.dumps(probs))
    return p


@pytest.fixture(scope="session")
def app(sample_probabilities_path: Path) -> FastAPI:
    """Create a fresh FastAPI app with mocked engine path."""
    os.environ["PROBABILITIES_PATH"] = str(sample_probabilities_path)
    # Re-import after env override
    from app.main import create_app
    return create_app()


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP client pointed at the test app."""
    from app.simulation.engine import initialise_engine
    from app.simulation.provider import initialise_provider, get_provider
    initialise_provider(os.environ["PROBABILITIES_PATH"])
    initialise_engine(
        provider=get_provider(),
        num_simulations=500,
    )

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture()
def valid_match_state() -> dict:
    return {
        "target_runs": 180,
        "current_runs": 138,
        "balls_left": 24,
        "wickets_down": 4,
    }
