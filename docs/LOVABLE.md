# Connecting Lovable to ClipOS Backend

## Environment variables to add in Lovable

In your Lovable project settings → Environment Variables:

```
VITE_SUPABASE_URL=https://xxxx.supabase.co        # same as backend
VITE_SUPABASE_ANON_KEY=eyJ...                      # anon key (not service key)
VITE_API_URL=https://clipos-api.up.railway.app     # your Railway URL
```

---

## Supabase client setup in Lovable

```typescript
// src/lib/supabase.ts
import { createClient } from '@supabase/supabase-js'

export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
)
```

---

## How to call the ClipOS API from Lovable

Every API call needs the Supabase JWT token:

```typescript
// src/lib/api.ts
import { supabase } from './supabase'

const API_URL = import.meta.env.VITE_API_URL

async function apiCall(path: string, options: RequestInit = {}) {
  const { data: { session } } = await supabase.auth.getSession()
  
  const res = await fetch(`${API_URL}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${session?.access_token}`,
      ...options.headers,
    },
  })

  if (!res.ok) {
    const err = await res.json()
    throw new Error(err.error || 'API error')
  }

  return res.json()
}

// Start processing a URL
export async function processUrl(url: string, platforms: string[], niche: string, captionStyle: string) {
  return apiCall('/api/process', {
    method: 'POST',
    body: JSON.stringify({ url, platforms, niche, caption_style: captionStyle }),
  })
}

// Approve a clip
export async function approveClip(clipId: string, swipeDurationMs: number) {
  return apiCall(`/api/clips/${clipId}/approve`, {
    method: 'POST',
    body: JSON.stringify({ swipe_duration_ms: swipeDurationMs }),
  })
}

// Skip a clip
export async function skipClip(clipId: string, swipeDurationMs: number) {
  return apiCall(`/api/clips/${clipId}/skip`, {
    method: 'POST',
    body: JSON.stringify({ swipe_duration_ms: swipeDurationMs }),
  })
}

// Get taste profile
export async function getTasteProfile() {
  return apiCall('/api/users/taste-profile')
}

// Get usage
export async function getUsage() {
  return apiCall('/api/users/usage')
}
```

---

## Realtime job polling (use this instead of HTTP polling)

```typescript
// Subscribe to job status changes via Supabase Realtime
function subscribeToJob(jobId: string, onUpdate: (job: any) => void) {
  const channel = supabase
    .channel(`job-${jobId}`)
    .on(
      'postgres_changes',
      {
        event: 'UPDATE',
        schema: 'public',
        table: 'jobs',
        filter: `id=eq.${jobId}`,
      },
      (payload) => onUpdate(payload.new)
    )
    .subscribe()

  return () => supabase.removeChannel(channel)
}

// Usage in React
useEffect(() => {
  if (!jobId) return
  const unsub = subscribeToJob(jobId, (job) => {
    setJobStatus(job.status)
    setProgressStep(job.progress_step)
    if (job.status === 'done') {
      loadClips(jobId)
    }
  })
  return unsub
}, [jobId])
```

---

## Starter prompt for Lovable

Copy-paste this as your first Lovable message:

---

Build a mobile-first web app called ClipOS.

Design system:
- Dark theme: background #0A0A0A, surface #111111
- Accent: #FF4D1C (orange-red)
- Success: #00E5A0 (green)
- Warning: #FFD600 (yellow)
- Font: IBM Plex Mono for all text
- Border radius: 4-6px (sharp, not round)
- Borders: 1px solid #1E1E1E

The app has 4 screens connected via a bottom tab bar:

**Tab 1 — New (+ icon)**
URL input screen:
- Large text input "Paste YouTube, Spotify or podcast URL"
- Platform toggle pills: TikTok (♪), Reels (◎), Shorts (▶) — multi-select
- Niche selector: grid of pill buttons (Business, Finance, Fitness, Tech, Comedy, True Crime, Cooking, Education)
- Caption style: 4 cards in 2x2 grid (Bold Word, Subtitle Pill, Emphasis Pop, Minimal)
- Big CTA button "Generate Clips →" — disabled until URL is pasted
- "Try with example podcast" secondary button

When submitted:
- Calls POST /api/process with { url, platforms, niche, caption_style }
- Stores returned job_id
- Navigates to processing screen

**Processing screen (shown after submit):**
- Animated ✂ logo spinning
- 4-step progress list: Downloading → Transcribing → Scoring → Extracting
- Each step shows animated dots while active, checkmark when complete
- Uses Supabase Realtime to watch jobs table for status changes
- Auto-navigates to Clips tab when status = 'done'

**Tab 2 — Clips (✂ icon)**
Clip review screen:
- Filter tabs at top: All | TikTok ♪ | Reels ◎ | Shorts ▶
- Clips sorted by best score for active platform
- Each ClipCard shows:
  - Waveform visualization area (top, dark bg)
  - Timestamp badges (start → end, duration)
  - HOOK score badge (green if ≥90, yellow if ≥75)
  - Platform scores: TikTok / Reels / Shorts numbers
  - Hook text in italic
  - Three buttons: ✕ Skip | ✎ Edit | ✓ Approve
- Swipe right to approve, swipe left to skip
- Track swipe_duration_ms (time from touch start to release)
- Send swipe_duration_ms to approve/skip API calls
- Approved clips show green border + checkmark
- When clips approved: show banner "X clips ready → Review queue"

Edit bottom sheet (slides up from bottom):
- AI hook rewrite suggestions (3 options, tap to select)
- Caption text editor
- Save button

**Tab 3 — Queue (▶ icon) + badge count**
Publish queue screen:
- List of approved clips
- Status dot per clip: grey=scheduled, yellow=posting, green=posted
- Per clip: schedule time dropdown + Post → button
- "Publish All" button top right
- After posting: earnings estimate section
  - 3 columns: TikTok / Reels / Shorts estimated earnings
  - Disclaimer text about estimates

Connect to Supabase using these env vars:
- VITE_SUPABASE_URL
- VITE_SUPABASE_ANON_KEY

Call the ClipOS API at VITE_API_URL with Bearer token from Supabase session.

Start by building the URL input screen and the clip review screen with mock data.
