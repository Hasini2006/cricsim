# 🏏 CricSim — Real-Time IPL Win Probability Engine

> A production-grade full-stack cricket analytics platform that predicts T20 run-chase win probabilities using Monte Carlo simulation powered by real IPL ball-by-ball data.

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                    Next.js 15 Frontend (Port 3000)               │
│  Dashboard / Input Form / Probability Gauge / Match Summary      │
└───────────────────────────┬─────────────────────────────────────┘
                            │ Axios + TanStack Query
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│              FastAPI Backend (Port 8000)                         │
│                                                                  │
│   POST /api/v1/simulate                                          │
│   GET  /api/v1/health                                            │
│   GET  /api/v1/cache/stats                                       │
│                                                                  │
│   ┌──────────┐  ┌────────────────┐  ┌──────────────────────┐   │
│   │ Pydantic │  │  Service Layer  │  │  Exception Handlers  │   │
│   │ Schemas  │  │ (Orchestration) │  │  (Structured JSON)   │   │
│   └──────────┘  └───────┬────────┘  └──────────────────────┘   │
│                         │                                        │
│          ┌──────────────┤                                        │
│          │   Redis Cache │  (TTL: 60s, Deterministic Keys)      │
│          └──────┬────────┘                                       │
│                 │                                                 │
│     ┌───────────▼──────────────────┐                            │
│     │     Monte Carlo Engine        │                            │
│     │   NumPy • 10,000 Simulations  │                            │
│     │   Phase-Stratified IPL Probs  │                            │
│     └───────────────────────────────┘                            │
└─────────────────────────────────────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Redis (Port 6379)                              │
│         Deterministic Keys • 60s TTL • Hit/Miss Tracking         │
└─────────────────────────────────────────────────────────────────┘
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 15, TypeScript, TailwindCSS |
| **State Management** | TanStack Query v5 |
| **HTTP Client** | Axios |
| **Charts** | Recharts |
| **Backend** | Python 3.11, FastAPI, Uvicorn |
| **Simulation** | NumPy (vectorised Monte Carlo) |
| **Data** | Pandas (IPL Kaggle dataset) |
| **Cache** | Redis 7 (async) |
| **Validation** | Pydantic v2 |
| **Testing** | Pytest + pytest-asyncio + pytest-cov |
| **Containers** | Docker, Docker Compose |

---

## Project Structure

```
cricsim/
├── backend/
│   ├── app/
│   │   ├── api/v1/endpoints/    # health, simulate, cache
│   │   ├── cache/               # Redis async client
│   │   ├── core/                # config, logging
│   │   ├── schemas/             # Pydantic models
│   │   ├── services/            # orchestration layer
│   │   ├── simulation/          # Monte Carlo engine
│   │   ├── utils/               # exceptions
│   │   └── main.py              # FastAPI app factory
│   ├── data/
│   │   ├── raw/                 # Place Kaggle CSVs here
│   │   ├── processed/           # probabilities.json (auto-generated)
│   │   └── versioned/           # model_v1.json
│   ├── scripts/preprocess.py    # Data pipeline
│   ├── tests/                   # Pytest test suite
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── app/                     # Next.js App Router pages
│   ├── components/              # UI components
│   ├── hooks/                   # React Query hooks
│   ├── lib/                     # Providers
│   ├── services/                # Axios API service
│   ├── types/                   # TypeScript types
│   └── Dockerfile
└── docker-compose.yml
```

---

## Installation & Running Locally

### Prerequisites

- Python 3.11+
- Node.js 20+
- Redis (or use Docker)

### Backend

```bash
cd backend

# (Optional) Use a virtualenv
python3 -m venv .venv && source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Generate probability distributions (uses synthetic IPL data if no CSVs present)
python scripts/preprocess.py

# (Optional) Use real IPL Kaggle data
# 1. Download from https://www.kaggle.com/datasets/patrickb1912/ipl-complete-dataset-20082020
# 2. Place deliveries.csv and matches.csv in data/raw/
# 3. Re-run: python scripts/preprocess.py

# Start the API server
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend

npm install
npm run dev     # http://localhost:3000
```

---

## Running with Docker

### Single command start

```bash
docker compose up --build
```

This will start:
- **Redis** on port `6379`
- **Backend API** on port `8000`
- **Frontend** on port `3000`

Services start in dependency order (Redis → Backend → Frontend) using health checks.

Visit **http://localhost:3000** to use the application.

---

## Using Real IPL Data (Kaggle)

1. Download the [IPL Complete Dataset (2008-2020)](https://www.kaggle.com/datasets/patrickb1912/ipl-complete-dataset-20082020)
2. Extract `deliveries.csv` and `matches.csv`
3. Copy them to `backend/data/raw/`
4. Run the preprocessing pipeline:
   ```bash
   cd backend && python scripts/preprocess.py
   ```
5. Restart the backend — it will load the newly generated `data/processed/probabilities.json`

---

## API Examples

### Health Check

```bash
curl http://localhost:8000/api/v1/health
```

```json
{
  "status": "healthy",
  "redis": "connected"
}
```

### Run Simulation

```bash
curl -X POST http://localhost:8000/api/v1/simulate \
  -H "Content-Type: application/json" \
  -d '{
    "target_runs": 180,
    "current_runs": 138,
    "balls_left": 24,
    "wickets_down": 4
  }'
```

```json
{
  "win_probability": 67.42,
  "simulations": 10000,
  "latency_ms": 13.2,
  "cache_hit": false
}
```

Second request (cached):
```json
{
  "win_probability": 67.42,
  "simulations": 10000,
  "latency_ms": 0.8,
  "cache_hit": true
}
```

### Cache Statistics

```bash
curl http://localhost:8000/api/v1/cache/stats
```

```json
{
  "total_requests": 42,
  "cache_hits": 35,
  "cache_misses": 7,
  "hit_rate_percent": 83.33,
  "redis_connected": true
}
```

### Validation Error Example

```bash
curl -X POST http://localhost:8000/api/v1/simulate \
  -H "Content-Type: application/json" \
  -d '{"target_runs": 150, "current_runs": 160, "balls_left": 12, "wickets_down": 3}'
```

```json
{
  "error": "VALIDATION_ERROR",
  "detail": [
    {
      "field": "current_runs",
      "message": "current_runs (160) must be less than target_runs (150)"
    }
  ]
}
```

---

## Running Tests

```bash
cd backend
pytest tests/ -v --cov=app --cov-report=term-missing
```

Test suite covers:
- `test_api.py` — All HTTP endpoints
- `test_cache.py` — Redis cache layer (mocked)
- `test_simulation.py` — Monte Carlo engine correctness
- `test_validation.py` — Pydantic schema validation

---

Results are cached with deterministic keys that include match state, venue, and batting team parameters to ensure context-aware caching:
```
cricsim:target_180:score_138:balls_24:wickets_4:venue_Eden Gardens:team_Kolkata Knight Riders
```

TTL: **60 seconds**

---

## Probability Phase Segmentation

The Monte Carlo engine uses separate outcome distributions for three match phases, derived from IPL historical data:

| Phase | Overs | Key Characteristics |
|---|---|---|
| Powerplay | 1–6 | More dot balls, moderate boundaries |
| Middle | 7–15 | Higher singles rate, fewer sixes |
| Death | 16–20 | Aggressive batting, highest six rate |

Each phase has distributions over outcomes: `0, 1, 2, 3, 4, 6, W`

---

## Screenshots

> _(Add screenshots of the dashboard, results card, and probability gauge here)_

---

## Future Improvements

- [x] **Venue & pitch factors** — Adjust distributions by ground
- [x] **Team factors** — Adjust distributions by batting team
- [ ] **Player-specific bowling economy** — Weight death over probabilities by current bowler
- [ ] **Live score ingestion** — Integrate with CricAPI / Cricbuzz for live matches
- [ ] **Historical accuracy tracking** — Compare predictions vs actual match outcomes
- [ ] **Match momentum feature** — Weight recent 5-ball run rate into simulation
- [ ] **PostgreSQL persistence** — Store simulation history for analytics
- [ ] **Prometheus metrics** — Expose `/metrics` endpoint for Grafana dashboard
- [ ] **WebSocket live updates** — Push predictions as the match progresses
