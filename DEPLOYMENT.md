# Deployment Information

**Student Name:** Mai Tấn Thành
**Student ID:** 2A202600127
**Date:** 17/4/2026
**Repository:** https://github.com/xandrosworld/2A202600127-MaiTanThanh-Day12

## Public URL
https://2a202600127-maitanthanh-day12-production.up.railway.app

## Platform
Railway

## Ready Configuration Files
- `06-lab-complete/railway.toml`
- `06-lab-complete/render.yaml`

## Local Verification Commands

### Health Check
```bash
curl http://localhost:8000/health
```

Expected response shape:

```json
{
  "status": "ok"
}
```

### API Test With Authentication
```bash
curl -X POST http://localhost:8000/ask \
  -H "X-API-Key: YOUR_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"user_id\":\"test\",\"question\":\"Hello\"}"
```

### Session Retrieval
```bash
curl -H "X-API-Key: YOUR_KEY" http://localhost:8000/sessions/YOUR_SESSION_ID
```

### Usage Check
```bash
curl -H "X-API-Key: YOUR_KEY" http://localhost:8000/usage/test
```

## Environment Variables To Set In Cloud
- `PORT`
- `REDIS_URL`
- `AGENT_API_KEY`
- `JWT_SECRET`
- `OPENAI_API_KEY`
- `LOG_LEVEL`
- `RATE_LIMIT_PER_MINUTE`
- `MONTHLY_BUDGET_USD`

## Deployment Steps

### Railway
```bash
cd 06-lab-complete
railway login
railway init
railway up
railway domain
```

### Render
1. Push the repository to GitHub.
2. Create a new Blueprint service in Render.
3. Point Render to `06-lab-complete/render.yaml` or set the service root directory to `06-lab-complete`.
4. Set the secret environment variables.
5. Deploy and record the public URL here.

## Post-Deploy Verification
1. `GET /health` returns `200`.
2. `POST /ask` without API key returns `401`.
3. `POST /ask` with API key returns `200`.
4. Repeated requests above the configured threshold return `429`.
5. Session history remains available across repeated requests.

Verified on Railway at `https://2a202600127-maitanthanh-day12-production.up.railway.app`:

- `GET /health` returned `200` with `environment=production` and Redis-backed storage.
- Unauthorized `POST /ask` returned `401`.
- Authorized `POST /ask` with `X-API-Key: dev-key-change-me-in-production` returned `200`.
- `GET /sessions/{session_id}` returned `200` and preserved conversation history.
- `GET /usage/demo` returned `200`.
- Rate-limit result for `user_id=rateuser` was `200` for requests `1..10`, then `429` on request `11`.

## Screenshots
- [Deployment dashboard](screenshots/dashboard.png)
- [Service health](screenshots/running.png)
- [Cloud API test](screenshots/test.png)

## Current Blockers
- None. Cloud deployment is live, verification is complete, and screenshots are included in the repository.
