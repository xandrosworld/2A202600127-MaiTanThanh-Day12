# Lab 12 Complete Production Agent

This folder contains a production-oriented FastAPI agent that combines the Day 12 topics in one project:

- 12-factor configuration with environment variables
- API key authentication
- rate limiting
- monthly cost guard
- health and readiness probes
- graceful shutdown hooks
- stateless session storage with Redis fallback
- Docker multi-stage build
- Docker Compose stack with Redis and Nginx

## Project Structure

```text
06-lab-complete/
|-- app/
|   |-- main.py
|   |-- config.py
|   |-- auth.py
|   |-- rate_limiter.py
|   |-- cost_guard.py
|   `-- session_store.py
|-- utils/
|   `-- mock_llm.py
|-- Dockerfile
|-- docker-compose.yml
|-- nginx.conf
|-- .env.example
|-- railway.toml
|-- render.yaml
`-- check_production_ready.py
```

## Local Python Run

1. Create `.env` from `.env.example`.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Start the app. `app/config.py` loads `.env` automatically:

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000
```

4. Test it:

```bash
curl http://localhost:8000/health

curl -X POST http://localhost:8000/ask \
  -H "X-API-Key: dev-key-change-me-in-production" \
  -H "Content-Type: application/json" \
  -d "{\"user_id\":\"demo\",\"question\":\"What is Docker?\"}"
```

## Docker Compose Run

```bash
copy .env.example .env
docker compose up --build
```

Services:

- `nginx` exposes port `80`
- `agent` runs the FastAPI app
- `redis` stores shared rate-limit, budget, and session state

Test through Nginx:

```bash
curl http://localhost/health
curl -X POST http://localhost/ask \
  -H "X-API-Key: dev-key-change-me-in-production" \
  -H "Content-Type: application/json" \
  -d "{\"user_id\":\"demo\",\"question\":\"Explain Redis\"}"
```

## Deployment

- `railway.toml` is ready for Railway.
- `render.yaml` is aligned with the final project settings.
- You still need to set real secret values for:
  - `AGENT_API_KEY`
  - `JWT_SECRET`
  - `REDIS_URL` in production, because the final project is required to stay stateless across instances
  - `OPENAI_API_KEY` if you want a real model instead of the mock

## Validation

Run:

```bash
python check_production_ready.py
```

Local Docker validation already completed on this machine:

- image size: `284 MB`
- `/health` via Nginx: `200`
- `/ask` without API key: `401`
- `/ask` with API key: `200`
- `/sessions/{session_id}` with API key: `200`
- rate limit: first 10 requests accepted, next request returned `429`
- scaling check with `--scale agent=3`: requests were served by multiple instances while session history stayed in Redis

## Known Environment Blockers

- No Railway/Render login has been provided, so the public URL and screenshots are still pending deployment.
