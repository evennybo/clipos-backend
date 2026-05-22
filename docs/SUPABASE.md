# Supabase Setup — Run this in your SQL editor

## Step 1: Create tables

```sql
-- Enable UUID extension
create extension if not exists "pgcrypto";

-- Jobs table
create table public.jobs (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade not null,
  url text not null,
  platforms text[] not null default '{"tiktok","reels","shorts"}',
  niche text not null default 'General',
  caption_style text not null default 'bold',
  status text not null default 'queued',
  progress_step int default 0,
  error text,
  transcript jsonb,
  duration_seconds int,
  source_file_path text,
  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

-- Clips table
create table public.clips (
  id uuid primary key default gen_random_uuid(),
  job_id uuid references public.jobs(id) on delete cascade not null,
  user_id uuid references auth.users(id) on delete cascade not null,
  start_seconds float not null,
  end_seconds float not null,
  duration_seconds float not null,
  transcript_excerpt text,
  hook_text text,
  hook_score int,
  tiktok_score int,
  reels_score int,
  shorts_score int,
  reason text,
  caption_style text default 'bold',
  caption_tiktok text,
  caption_reels text,
  caption_shorts text,
  file_url text,
  file_path text,
  status text default 'pending',
  approved_at timestamptz,
  swipe_duration_ms int,
  created_at timestamptz default now()
);

-- Taste profiles table
create table public.taste_profiles (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade not null unique,
  total_swipes int default 0,
  avg_swipe_ms int,
  hook_type_scores jsonb default '{}',
  preferred_duration_range int[],
  top_patterns text[] default '{}',
  niche text,
  updated_at timestamptz default now()
);

-- Usage tracking table
create table public.usage (
  id uuid primary key default gen_random_uuid(),
  user_id uuid references auth.users(id) on delete cascade not null,
  month text not null,
  clips_generated int default 0,
  clips_posted int default 0,
  unique(user_id, month)
);
```

## Step 2: Row Level Security

```sql
-- Enable RLS on all tables
alter table public.jobs enable row level security;
alter table public.clips enable row level security;
alter table public.taste_profiles enable row level security;
alter table public.usage enable row level security;

-- Jobs: users can only see their own
create policy "Users see own jobs" on public.jobs
  for all using (auth.uid() = user_id);

-- Clips: users can only see their own
create policy "Users see own clips" on public.clips
  for all using (auth.uid() = user_id);

-- Taste profiles: users own their profile
create policy "Users own taste profile" on public.taste_profiles
  for all using (auth.uid() = user_id);

-- Usage: users see their own usage
create policy "Users see own usage" on public.usage
  for all using (auth.uid() = user_id);

-- Backend service role bypasses RLS (uses service key)
-- No extra setup needed — service role always bypasses RLS
```

## Step 3: Storage bucket

```sql
-- Run in SQL editor
insert into storage.buckets (id, name, public)
values ('clips', 'clips', false);

-- Storage policy: users can read their own clips
create policy "Users read own clips" on storage.objects
  for select using (
    bucket_id = 'clips' and
    auth.uid()::text = (storage.foldername(name))[1]
  );

-- Service role handles writes (no policy needed for service key)
```

## Step 4: Realtime

Enable realtime on the jobs table so Lovable can subscribe:

Go to: Supabase Dashboard → Database → Replication → Tables
Enable realtime for: jobs, clips

Or run:
```sql
alter publication supabase_realtime add table public.jobs;
alter publication supabase_realtime add table public.clips;
```

## Step 5: Indexes for performance

```sql
create index idx_jobs_user_id on public.jobs(user_id);
create index idx_jobs_status on public.jobs(status);
create index idx_clips_job_id on public.clips(job_id);
create index idx_clips_user_id on public.clips(user_id);
create index idx_clips_status on public.clips(status);
create index idx_usage_user_month on public.usage(user_id, month);
```
