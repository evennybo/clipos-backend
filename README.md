# ClipOS Backend

Short-form clip generation API. Pairs with a Lovable frontend.

## Quick start

```bash
# 1. Clone and enter directory
cd clipos

# 2. Copy env file and fill in values
cp .env.example .env

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run Supabase SQL setup
# → Open docs/SUPABASE.md, run each SQL block in your Supabase SQL editor

# 5. Start Redis locally (for dev)
docker run -d -p 6379:6379 redis:alpine
# Update REDIS_URL=redis://localhost:6379 in .env for local dev

# 6. Start the API server
uvicorn backend.main:app --reload --port 8000

# 7. Start the Celery worker (separate terminal)
celery -A backend.tasks.pipeline worker --loglevel=info

# 8. Test the API
curl http://localhost:8000/health
# → {"status":"ok","service":"clipos-api"}

# 9. API docs (dev only)
open http://localhost:8000/docs
```

## Connect Lovable frontend

See `docs/LOVABLE.md` for:
- Environment variables to add to Lovable
- Supabase client setup
- API helper functions to paste in
- Full starter prompt for Lovable

## Deploy to Railway

```bash
# Install Railway CLI
npm i -g @railway/cli

# Login and init
railway login
railway init

# Add environment variables
railway variables set SUPABASE_URL=...
railway variables set SUPABASE_SERVICE_KEY=...
railway variables set ANTHROPIC_API_KEY=...
railway variables set ASSEMBLYAI_API_KEY=...
railway variables set REDIS_URL=...
railway variables set FRONTEND_URL=https://your-app.lovable.app

# Deploy
railway up

# Add Celery worker service in Railway dashboard
# Start command: celery -A backend.tasks.pipeline worker --loglevel=info --concurrency=2
```

## Project structure

```
clipos/
├── CLAUDE.md          ← Claude Code context (read first)
├── backend/
│   ├── main.py        ← FastAPI entry point
│   ├── core/          ← Config, Supabase client, auth
│   ├── routers/       ← API endpoints
│   ├── services/      ← Business logic (transcription, scoring, ffmpeg)
│   ├── tasks/         ← Celery pipeline
│   └── models/        ← Pydantic schemas
├── docs/
│   ├── SUPABASE.md    ← SQL setup scripts
│   └── LOVABLE.md     ← Frontend connection guide + starter prompt
├── Dockerfile
├── railway.toml
├── requirements.txt
└── .env.example
```

## API endpoints

| Method | Path | Description |
|--------|------|-------------|
| POST | /api/process | Start clip generation job |
| GET | /api/jobs/{id} | Get job status + clips |
| GET | /api/jobs | List user's jobs |
| POST | /api/clips/{id}/approve | Approve a clip |
| POST | /api/clips/{id}/skip | Skip a clip |
| POST | /api/clips/{id}/rerender | Re-render with new caption style |
| GET | /api/users/taste-profile | Get creator taste analytics |
| GET | /api/users/usage | Get monthly usage + limits |
| GET | /health | Health check |
