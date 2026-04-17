# Day 12 Lab - Mission Answers

**Student Name:** Mai Tấn Thành
**Student ID:** 2A202600127
**Date:** 17/4/2026
**Repository:** https://github.com/xandrosworld/2A202600127-MaiTanThanh-Day12

## Part 1: Localhost vs Production

### Exercise 1.1: Anti-patterns found
1. `01-localhost-vs-production/develop/app.py` hardcodes `OPENAI_API_KEY`, which would leak immediately if pushed to a public repository.
2. The same file hardcodes `DATABASE_URL`, so infrastructure configuration is tied to source code instead of environment variables.
3. Secrets are printed in logs with `print(f"[DEBUG] Using key: {OPENAI_API_KEY}")`, which is a direct credential exposure risk.
4. The app binds only to `localhost`, so it is not container-friendly and cannot accept traffic from outside the host.
5. The port is hardcoded to `8000` instead of reading `PORT`, which breaks common cloud deployment platforms.
6. `reload=True` is enabled in the run command, which is useful for local development but unsafe and wasteful in production.
7. There is no `/health` endpoint, so a platform cannot detect failure and restart the service automatically.
8. Configuration such as `DEBUG` and `MAX_TOKENS` is embedded in code rather than controlled by deploy-time config.

### Exercise 1.3: Comparison table

| Feature | Develop | Production | Why Important? |
|---------|---------|------------|----------------|
| Config | Hardcoded in `app.py` | Centralized in `config.py` via env vars | Supports 12-factor deployment and different environments |
| Secrets | Hardcoded credentials | Loaded from environment | Prevents leaks in Git and logs |
| Host and port | `localhost:8000` fixed | `HOST` and `PORT` configurable | Needed for Docker, Railway, Render |
| Health check | Missing | `/health` and `/ready` | Enables liveness and readiness probes |
| Logging | Plain `print()` and secret exposure | Structured logging without secret values | Safer and easier to monitor |
| Shutdown | Abrupt | Graceful shutdown hooks | Avoids dropped in-flight requests |

### Discussion answers
1. If a hardcoded API key is pushed to a public GitHub repo, the key must be treated as compromised immediately and rotated.
2. Stateless design matters because requests may hit different instances after scaling; shared state must live in Redis or another external store.
3. Dev/prod parity means keeping development and production behavior close enough that deploy-time surprises are minimized.

## Part 2: Docker

### Exercise 2.1: Dockerfile questions
1. Base image used in the final project: `python:3.11-slim`.
2. Working directory in the final project Dockerfile: `/app`.
3. The Dockerfile is multi-stage: builder stage installs dependencies, runtime stage copies only the required artifacts.
4. The runtime image creates a non-root user `agent`, which is safer than running as root.

### Exercise 2.3: Image size comparison
- Develop example target size from section notes: about `800 MB`.
- Production multi-stage target size from section notes: about `160 MB`.
- Difference from notes: about `80%` smaller.
- Final project image built locally as `06-lab-complete-agent:latest` with size `284 MB`.
- Requirement check: passed, because the final image is below the `500 MB` limit.

### Discussion answers
1. `COPY requirements.txt` before `COPY . .` lets Docker cache the dependency layer so code-only changes do not reinstall packages every build.
2. `.dockerignore` should exclude `.env`, `venv/`, `__pycache__/`, `.git/`, and local junk so secrets and unnecessary files do not enter the image.
3. If the app must read files from disk, a bind mount or named volume can be mounted into the container through Docker Compose.

## Part 3: Cloud Deployment

### Exercise 3.1: Railway deployment
- Prepared config file: `06-lab-complete/railway.toml`
- Deploy method used: GitHub-connected Railway service with `Root Directory = 06-lab-complete`, `Builder = Dockerfile`, and Railway Redis attached through `REDIS_URL`
- Public URL: `https://2a202600127-maitanthanh-day12-production.up.railway.app`
- Screenshots:
  - `screenshots/dashboard.png`
  - `screenshots/running.png`
  - `screenshots/test.png`

### Platform choice notes
- Railway or Render is suitable for MVP/demo delivery because setup is fast and infra management is minimal.
- Cloud Run is a better next step when you want stronger production controls and CI/CD.
- Cold start matters for AI apps because model loading and dependency initialization can increase first-request latency.

## Part 4: API Security

### Exercise 4.1-4.3: Test results
- Verified locally with `fastapi.testclient.TestClient` against `06-lab-complete/app/main.py`.
- `GET /health` returned `200`.
- Unauthorized `POST /ask` returned `401`.
- Authorized `POST /ask` with `X-API-Key: dev-key-change-me` returned `200`.
- Session retrieval `GET /sessions/{session_id}` returned `200`.
- Rate-limit test results for 11 consecutive requests:
  - `200,200,200,200,200,200,200,200,200,200,429`
- Usage endpoint after 10 accepted requests returned:
  - `{"month":"2026-04","total_cost_usd":0.000136,"request_count":10,"budget_limit_usd":10.0}`
- Docker-based verification completed locally through Nginx on `http://localhost`:
  - `/health` returned `200`
  - unauthorized `/ask` returned `401`
  - authorized `/ask` returned `200`
  - `/sessions/{session_id}` returned `200`
  - rate-limit result was `200,200,200,200,200,200,200,200,200,200,429`
  - `/usage/rateuser` returned `{"month":"2026-04","total_cost_usd":0.000135,"request_count":10,"budget_limit_usd":10.0}`
- Cloud verification completed on Railway at `https://2a202600127-maitanthanh-day12-production.up.railway.app`:
  - `/health` returned `200`
  - unauthorized `/ask` returned `401`
  - authorized `/ask` returned `200`
  - `/sessions/{session_id}` returned `200`
  - `/usage/demo` returned `200`
  - rate-limit result for `user_id=rateuser` was `200` on requests `1..10`, then `429` on request `11`

### Exercise 4.4: Cost guard implementation
The final project implements a monthly budget guard in `06-lab-complete/app/cost_guard.py`. It estimates request cost from input and output token counts, stores usage per user, and blocks further requests with HTTP `402` when the configured monthly budget is exceeded. Redis is used when available so usage stays consistent across instances; otherwise it falls back to memory for local development.

### Discussion answers
1. API keys are enough for simple service-to-service protection; JWT is better when you need user identity and roles; OAuth2 is better when integrating third-party identity providers.
2. A default of `10 req/min` is reasonable for this lab because it protects cost while still allowing interactive testing.
3. If an API key leaks, rotate it, invalidate the old one, inspect logs, and tighten distribution/access controls.

## Part 5: Scaling & Reliability

### Exercise 5.1-5.5: Implementation notes
- `GET /health` is implemented for liveness checks.
- `GET /ready` is implemented for readiness checks.
- Graceful shutdown is handled through SIGTERM/SIGINT hooks and FastAPI lifespan.
- Stateless session storage is implemented in `06-lab-complete/app/session_store.py`.
- Shared state uses Redis when available; otherwise the app falls back to memory for local non-Docker runs.
- Nginx is included in `06-lab-complete/nginx.conf` and `docker-compose.yml` to support reverse proxying and multi-instance-ready topology.
- Local Docker scaling verification completed with `docker compose up -d --scale agent=3`.
- Six sequential requests with the same `session_id` were served by `2` unique agent instances while conversation history stayed intact in Redis.

### Why stateless matters
If one request is served by instance A and the next request is served by instance B, the conversation still works because session state is stored outside the process.

### Test status
- Local code validation: completed with `py_compile`
- Local runtime smoke test: completed for health, auth, session retrieval, usage tracking, and rate limiting
- Docker stack verification: completed locally
- Docker scaling test: completed locally with Redis-backed session continuity

## Part 6: Final Project

### Final project summary
The completed project lives in `06-lab-complete` and includes:

- `app/main.py`
- `app/config.py`
- `app/auth.py`
- `app/rate_limiter.py`
- `app/cost_guard.py`
- `app/session_store.py`
- `utils/mock_llm.py`
- `Dockerfile`
- `docker-compose.yml`
- `.env.example`
- `railway.toml`
- `render.yaml`
- `README.md`

### Remaining blockers before final submission
1. No functional blockers remain. Final step is only to keep the repository public and submit the GitHub URL.
