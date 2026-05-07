# RegVerify API

A FastAPI backend that evaluates event registrations for fraud using rule-based pre-checks and an AI model (DeepSeek), storing results in a local SQLite database.

## Run & Operate

- `uvicorn main:app --host 0.0.0.0 --port 5000` — run the API server (port 5000)
- Required env: `OPENAI_API_KEY` — API key for the AI model endpoint

## Stack

- Python 3.11, FastAPI, Uvicorn
- OpenAI-compatible client (DeepSeek model via custom base URL)
- SQLite (`registrations.db`) for evaluation history
- Pydantic for request validation

## Where things live

- `main.py` — single-file FastAPI app (routes, DB init, AI evaluation logic)
- `requirements.txt` — Python dependencies for deployment
- `registrations.db` — SQLite database (auto-created on startup)

## API Endpoints

- `GET /health` — health check
- `POST /evaluate` — evaluate a registration for fraud (returns score, label, signals)
- `GET /history` — last 20 evaluation records

## Architecture decisions

- Single-file layout keeps the app simple and easy to reason about
- SQLite used for persistence; suitable for low-to-medium traffic; swap for Postgres if scaling
- AI model called with low temperature (0.2) for deterministic scoring
- Pre-check rules run before the AI call to catch obvious fraud signals cheaply

## User preferences

- Entry point: `uvicorn main:app --host 0.0.0.0 --port 5000`
- Deployment target: autoscale
