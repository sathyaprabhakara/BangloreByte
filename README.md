# BangaloreByte API

AI-powered hyperlocal city-intelligence backend for Bengaluru.

## What this scaffold gives you

- FastAPI service with `/v1/ask` and `/v1/health`
- Ollama integration (`phi3:mini`) with Bangalore-focused prompt grounding
- Real ingestion fetchers for weather, traffic heuristics, and weekly events
- Retrieval layer abstraction (`CityRetriever`) ready to swap with Firestore vector search
- Redis query caching for hot questions (falls back gracefully if Redis is unavailable)
- Dockerfile for Cloud Run deployment

## Quick start

1. Create a virtual environment and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Set env vars:

```bash
cp .env.example .env
# BangaloreByte API

BangaloreByte is an experimental, developer-first backend that provides AI-powered, hyperlocal city intelligence for Bengaluru (Bengaluru/Bangalore). It's designed as a small, opinionated platform you can run locally to prototype useful city-aware assistants that answer questions like "Will it rain today in Koramangala?", "Are there events this weekend?", or "Is Silk Board congested right now?".

This README now covers what the project contains, how to run it locally, the architecture and tech choices, and practical next steps for evolving the system.

## Key capabilities

- FastAPI HTTP API with endpoints such as `/v1/ask` (question answering) and `/v1/health` (liveness).
- Local LLM integration via Ollama (HTTP generation) with a Bangalore-grounded system prompt.
- Ingestion modules that fetch and normalise local signals: `weather_feed`, `traffic_heuristic`, and `events_feed`.
- A retrieval abstraction (`CityRetriever`) that returns contextual snippets to ground LLM answers; easy to swap with a vector DB.
- Optional Redis caching for hot queries with graceful fallback when Redis is unavailable.
- Dockerfile prepared for containerised deployment (Cloud Run, ECS, etc.).

## Tech stack

- Backend: Python 3.11+ (or 3.12), FastAPI, Pydantic.
- Local model endpoint: Ollama HTTP API (default port 11434).
- Data & caching: Redis (optional) + local file seeds (data/seeds/events.json).
- Frontend (developer UI): React + Vite (separate `bangalorebyte-web` folder) — lightweight TypeScript single-page app used for prototyping UX.
- Dev tooling: Uvicorn for local serve, Dockerfile for container builds.

## Project layout

- [app/main.py](app/main.py) — FastAPI app bootstrap and CORS settings.
- [app/api/routes.py](app/api/routes.py) — API route handlers including `/v1/ask`.
- [app/services/ollama_client.py](app/services/ollama_client.py) — prompt construction and call to Ollama.
- [app/ingestion](app/ingestion) — fetchers: `weather_fetcher.py`, `traffic_fetcher.py`, `events_fetcher.py`.
- [app/services/retriever.py](app/services/retriever.py) — retrieval abstraction and context assembly.
- [app/services/cache.py](app/services/cache.py) — Redis-backed cache helper (falls back if Redis not present).
- [bangalorebyte-web](bangalorebyte-web) — Vite React web UI prototype (dev server runs on :5174).

Note: file paths above are workspace-relative links to the source. See the code for implementation details.

## How to run locally

1. Create and activate a Python virtualenv and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Config environment variables. Copy the example and update secrets as needed:

```bash
cp .env.example .env
# Edit .env to set OLLAMA_URL, OLLAMA_MODEL, OPENWEATHER_API_KEY, REDIS_URL, VITE_API_URL, etc.
```

3. Start the backend (development):

```bash
uvicorn app.main:app --reload --port 8000
```

4. Optional: run the frontend prototype (from `bangalorebyte-web`):

```bash
cd bangalorebyte-web
npm install
npm run dev
# Web UI will be available at http://localhost:5174 by default
```

5. Quick health check:

```bash
curl -i -H "Origin: http://localhost:5174" http://127.0.0.1:8000/v1/health
```

6. Ask the API (sample):

```bash
curl -X POST http://localhost:8000/v1/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"Is Silk Board worth taking right now?","locality":"HSR"}'
```

## Behaviour notes and implementation details

- The `/v1/ask` handler applies a short intent filter: greetings or very short/vague inputs skip retrieval and call the LLM directly so the model can reply conversationally.
- The retriever collects snippets from ingestion feeds and returns `sources` alongside the model answer. Source types currently include `traffic_heuristic`, `events_feed`, and `weather_feed`.
- `app/ingestion/events_fetcher.py` now computes a consistent weekly window (tomorrow → tomorrow+6 days, with Sundays handled to start Monday) and only returns future-dated events in IST.
- Ollama prompt is opinionated — the system prompt enforces short, local advice with a max token/word guidance and a witty Bangalore persona.
- Redis is optional — the code falls back gracefully if `REDIS_URL` is not reachable.

## Testing and development tips

- Unit tests: Add tests for prompt formatting, `events_fetcher` date-window logic, and `routes` intent routing.
- Manual testing: Use `curl` or the `bangalorebyte-web` UI to exercise typical queries (traffic, weather, events).
- Logging: Add structured logs (request_id, latency_ms, cache_hit) around the hot path (retrieval + LLM call) to help profile costs and latency.

## How to evolve this project

Below are pragmatic next steps ordered from low-effort → higher-effort production work:

1. Embeddings + Vector DB (medium effort)
  - Replace the simple retriever with a vector-search-backed retriever (Firestore + embeddings, or managed MME/FAISS/Weaviate).
  - Chunk documents from ingestion and embed them with OpenAI/embedding model, store with freshness metadata and locality tags.

2. Stronger ingestion and freshness (low → medium effort)
  - Add recurring ingestion via Cloud Scheduler / cron and Pub/Sub to run workers.
  - Integrate richer sources: BBMP traffic APIs, Waze/Bengaluru council feeds, meetup/eventbrite scraping, Google Places for POIs.

3. Safety, hallucination mitigation (medium effort)
  - Add explicit provenance in answers: show which sources contributed to each claim with confidence labels.
  - Filter or mark answers that rely solely on the LLM when no fresh sources are found.

4. Frontend & UX (low → medium effort)
  - Improve the `bangalorebyte-web` UI: richer cards, interactive maps for traffic, event RSVP integration, offline mode.
  - Add user feedback: thumbs up/down to collect signal for retriever ranking and caching.

5. Scale & infra (higher effort)
  - Move containers to Cloud Run or Kubernetes.
  - Use a managed vector DB and a model-hosting solution if Ollama is insufficient for production.
  - Add observability (Prometheus, Grafana or Cloud Monitoring) and tracing.
