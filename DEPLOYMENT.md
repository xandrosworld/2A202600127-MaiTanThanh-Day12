# Deployment Information

**Student Name:** Mai Tấn Thành
**Student ID:** 2A202600127
**Date:** 17/4/2026
**Repository:** https://github.com/xandrosworld/2A202600127-MaiTanThanh-Day12

## Public URL
Pending deployment. Fill this after Railway or Render finishes successfully.

## Platform
Pending deployment. Recommended first option: Railway or Render.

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

## Screenshots
- Pending deployment dashboard screenshot
- Pending service health screenshot
- Pending authenticated API test screenshot

## Current Blockers
- Local Docker verification is complete:
  - image built successfully
  - Redis, agent, and Nginx containers started successfully
  - authenticated and unauthenticated API tests passed
  - rate limiting passed
  - Redis-backed session persistence passed
- No cloud account login has been provided, so the public URL and screenshots are still pending.
