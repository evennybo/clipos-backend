# ClipOS — CLAUDE.md
# Read this fully before touching any file.

## What this is
ClipOS is an AI-powered short-form clip generator.
Long-form content (YouTube, podcasts, Spotify, direct upload)
goes in → platform-optimized clips for TikTok, Reels, Shorts come out.

The backend lives here. The frontend is a separate Lovable project
that connects to this API + the same Supabase instance.

---

## Project layout

```
clipos/
├── CLAUDE.md                  ← you are here
├── backend/
│   ├── main.py                ← FastAPI app entry point
│   ├── core/
│   │   ├── config.py          ← all env vars / settings
│   │   ├── supabase.py        ← supabase client singleton
│   │   └── cors.py            ← CORS config for Lovable frontend
│   ├── routers/
│   │   ├── process.py         ← POST /api/process (start job)
│   │   ├── jobs.py            ← GET /api/jobs/{job_id}
│   │   ├── clips.py           ← clip approve/skip/rerender
│   │   └── users.py           ← taste profile + account
│   ├── services/
│   │   ├── ingestion.py       ← yt-dlp wrapper
│   │   ├── transcription.py   ← AssemblyAI wrapper
│   │   ├── clip_scorer.py     ← Claude API scoring
│   │   ├── clip_extractor.py  ← ffmpeg clip cutter
│   │   ├── caption_burner.py  ← ffmpeg caption overlay
│   │   └── hook_analyzer.py   ← hook scoring + rewrites
│   ├── tasks/
│   │   └── pipeline.py        ← Celery task chain
│   └── models/
│       └── schemas.py         ← all Pydantic models
├── requirements.txt
├── .env.example
├── Dockerfile
├── railway.toml
└── docs/
    ├── API.md                 ← full API contract for Lovable
    └── SUPABASE.md            ← table schemas + RLS policies
```

---

## Tech stack

| Layer | Tool | Why |
|---|---|---|
| Framework | FastAPI + Python 3.11 | Async, fast, typed |
| Queue | Celery + Redis (Upstash) | Long pipeline jobs |
| Database | Supabase (Postgres) | Same instance as Lovable frontend |
| Storage | Supabase Storage | Clip files, signed URLs |
| Auth | Supabase Auth | JWT verified in FastAPI middleware |
| Transcription | AssemblyAI | Word-level timestamps + diarization |
| AI Scoring | Claude API (claude-sonnet-4-20250514) | Structured JSON clip scoring |
| Video | ffmpeg + yt-dlp + mediapipe | Download, cut, reframe, caption |
| Deploy | Railway | Python workers + Celery workers |

---

## Environment variables

```bash
# Supabase
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_KEY=eyJ...          # service role key (not anon)
SUPABASE_STORAGE_BUCKET=clips

# APIs
ANTHROPIC_API_KEY=sk-ant-...
ASSEMBLYAI_API_KEY=...

# Redis (Upstash)
REDIS_URL=rediss://...               # note: rediss:// with SSL for Upstash

# App
FRONTEND_URL=https://your-lovable-app.lovable.app
ENVIRONMENT=development              # or production
MAX_AUDIO_DURATION_SECONDS=7200      # 2hr limit
FREE_TIER_CLIPS_PER_MONTH=10
PRO_TIER_CLIPS_PER_MONTH=500
```

---

## Supabase table schemas

### jobs
```sql
create table jobs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade,
  url text not null,
  platforms text[] not null,          -- ['tiktok','reels','shorts']
  niche text not null default 'General',
  caption_style text not null default 'bold',
  status text not null default 'queued',
  -- status values: queued|downloading|transcribing|scoring|extracting|done|failed
  progress_step int default 0,        -- 0-4
  error text,
  transcript jsonb,                   -- full word-timestamp JSON from AssemblyAI
  duration_seconds int,
  source_file_path text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);
```

### clips
```sql
create table clips (
  id uuid primary key default gen_random_uuid(),
  job_id uuid references jobs(id) on delete cascade,
  user_id uuid references auth.users(id) on delete cascade,
  start_seconds float not null,
  end_seconds float not null,
  duration_seconds float not null,
  transcript_excerpt text,
  hook_text text,
  hook_score int,                     -- 0-100
  tiktok_score int,
  reels_score int,
  shorts_score int,
  reason text,
  caption_style text default 'bold',
  caption_tiktok text,
  caption_reels text,
  caption_shorts text,
  file_url text,                      -- signed Supabase Storage URL
  file_path text,                     -- internal storage path
  status text default 'pending',
  -- status: pending|approved|skipped|exported|posted
  approved_at timestamptz,
  swipe_duration_ms int,              -- how long user took to decide (taste data)
  created_at timestamptz default now()
);
```

### taste_profiles
```sql
create table taste_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade unique,
  total_swipes int default 0,
  avg_swipe_ms int,
  hook_type_scores jsonb default '{}', -- {"question":0.8,"stat":0.9,"story":0.6}
  preferred_duration_range int[],      -- [21,34]
  top_patterns text[],
  niche text,
  updated_at timestamptz default now()
);
```

### usage
```sql
create table usage (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade,
  month text not null,                 -- '2025-01'
  clips_generated int default 0,
  clips_posted int default 0,
  unique(user_id, month)
);
```

---

## API contract (what Lovable calls)

### Start a job
```
POST /api/process
Authorization: Bearer {supabase_jwt}
Content-Type: application/json

{
  "url": "https://youtube.com/watch?v=...",
  "platforms": ["tiktok", "reels", "shorts"],
  "niche": "Business",
  "caption_style": "bold"
}

→ 200: { "job_id": "uuid" }
→ 429: { "error": "Monthly clip limit reached", "limit": 10, "used": 10 }
```

### Poll job status
```
GET /api/jobs/{job_id}
Authorization: Bearer {supabase_jwt}

→ 200: {
  "id": "uuid",
  "status": "scoring",
  "progress_step": 2,
  "clips": []              ← populated when status=done
}
```

### Get all user jobs
```
GET /api/jobs
Authorization: Bearer {supabase_jwt}

→ 200: { "jobs": [...] }
```

### Approve a clip
```
POST /api/clips/{clip_id}/approve
Authorization: Bearer {supabase_jwt}
{ "swipe_duration_ms": 800 }

→ 200: { "ok": true }
```

### Skip a clip
```
POST /api/clips/{clip_id}/skip
Authorization: Bearer {supabase_jwt}
{ "swipe_duration_ms": 400 }

→ 200: { "ok": true }
```

### Re-render with new caption style
```
POST /api/clips/{clip_id}/rerender
Authorization: Bearer {supabase_jwt}
{ "caption_style": "pill" }

→ 200: { "file_url": "https://..." }
```

### Get taste profile
```
GET /api/users/taste-profile
Authorization: Bearer {supabase_jwt}

→ 200: {
  "total_swipes": 47,
  "avg_swipe_ms": 1200,
  "hook_type_scores": { "stat": 0.9, "question": 0.7 },
  "preferred_duration_range": [21, 34],
  "top_patterns": ["Opens with stat", "21-34s length", "Single speaker"]
}
```

### Get usage
```
GET /api/users/usage
Authorization: Bearer {supabase_jwt}

→ 200: { "clips_generated": 7, "limit": 10, "month": "2025-01" }
```

---

## Clip scoring system prompt (use exactly)

```
You are an expert short-form video editor who has studied
thousands of viral clips across TikTok, Instagram Reels,
and YouTube Shorts.

Given a transcript with word-level timestamps, identify
the 8-12 best clip candidates.

For each clip score 0-100 per platform:

TIKTOK: Hook in first 1.5s, ideal 21-34s or 55-60s,
emotional resonance, rewatchability

REELS: Hook in first 2s, ideal 15-30s, aesthetic
narrative arc, visual-first

SHORTS: Hook in first 3s, ideal 45-60s, clear topic,
informative value, completion likelihood

Hook scoring modifiers:
- Starts mid-sentence: -30
- Opens with "So"/"Um"/"Well"/"Yeah": -20
- Direct question: +25
- Surprising stat or bold claim: +30
- Story that creates immediate tension: +35
- Named person or specific event: +15

Return ONLY valid JSON, no markdown, no explanation:
{
  "clips": [
    {
      "start_s": 0.0,
      "end_s": 0.0,
      "transcript_excerpt": "",
      "hook_text": "",
      "hook_score": 0,
      "tiktok_score": 0,
      "reels_score": 0,
      "shorts_score": 0,
      "reason": ""
    }
  ]
}
```

---

## Pipeline flow

```
POST /api/process
  → create job in Supabase (status: queued)
  → enqueue Celery task chain
  → return job_id immediately

Celery chain:
  1. download_task(job_id)
     → yt-dlp download to /tmp/{job_id}.mp3
     → update job: status=downloading → transcribing
     → update jobs.duration_seconds

  2. transcribe_task(job_id)
     → submit to AssemblyAI, poll until complete
     → store word-timestamp JSON in jobs.transcript
     → update job: status=scoring

  3. score_task(job_id)
     → build transcript string with timestamps
     → call Claude API with scoring prompt
     → parse JSON response → validate with Pydantic
     → store each clip in clips table (status=pending)
     → generate captions per platform
     → update job: status=extracting

  4. extract_task(job_id)
     → for each clip: ffmpeg cut + 9:16 reframe + caption burn
     → upload to Supabase Storage
     → update clip.file_url + clip.file_path
     → update job: status=done
     → cleanup /tmp files
```

---

## Rules for Claude Code

### Always do
- Use async/await throughout — never block the event loop
- Validate all inputs with Pydantic before DB writes
- Update job status in Supabase at start of every pipeline step
- Return job_id immediately from POST /api/process
- Use signed URLs (never public) for all Supabase Storage access
- Verify JWT on every protected endpoint using verify_jwt()
- Log job_id on every log line for traceability

### Never do
- Block main thread with ffmpeg/yt-dlp (always subprocess or asyncio)
- Store video/audio files longer than 24h (cleanup in extract_task)
- Call Claude API more than once per scoring job
- Expose SUPABASE_SERVICE_KEY to any response
- Process audio longer than MAX_AUDIO_DURATION_SECONDS
- Return 500 without a structured error body

### Error responses always look like
```json
{ "error": "human readable message", "code": "SNAKE_CASE_CODE" }
```

### File cleanup
```python
# Always run at end of extract_task
import glob, os
for f in glob.glob(f"/tmp/{job_id}*"):
    os.remove(f)
```

---

## Known gotchas (update as you discover more)

- AssemblyAI polling: use exponential backoff or you hit rate limits
- yt-dlp: some Spotify URLs need --extract-audio flag explicitly
- ffmpeg drawtext: escape colons in text with \\: not just \:
- Upstash Redis: use rediss:// (SSL) not redis://
- Supabase Storage signed URLs expire in 1hr by default — set to 86400
- mediapipe face detection fails on audio-only sources — check first
- Celery on Railway: needs separate worker dyno, not the web dyno
- AssemblyAI returns speaker labels as "A","B" — map to "Host","Guest"
```

---

## Deployment (Railway)

```toml
# railway.toml
[build]
builder = "DOCKERFILE"

[[services]]
name = "api"
startCommand = "uvicorn backend.main:app --host 0.0.0.0 --port $PORT"

[[services]]
name = "worker"
startCommand = "celery -A backend.tasks.pipeline worker --loglevel=info --concurrency=2"
```

---

## Lovable frontend connection

The Lovable project uses:
- Same Supabase project (share SUPABASE_URL + anon key)
- VITE_API_URL = your Railway backend URL
- Supabase Realtime to watch jobs table for status changes
- Supabase Auth for JWT — passes Bearer token to all API calls

When Lovable calls the API it always sends:
```
Authorization: Bearer {session.access_token}
```

The backend verifies this with the Supabase JWT secret.
