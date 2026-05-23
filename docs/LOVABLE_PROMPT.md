# ClipOS — Full Lovable Prompt
# Design system: Tactical Telemetry Dark × Industrial Brutalism × High-End Motion

Paste everything below the divider into Lovable as your first message.

---

Build a mobile-first web app called **ClipOS** — an AI-powered short-form clip generator for creators. Long-form YouTube videos and podcasts go in; viral TikTok, Reels, and Shorts clips come out.

---

## DESIGN SYSTEM — READ BEFORE WRITING A SINGLE LINE OF CODE

### Visual Atmosphere
Tactical Telemetry Dark. Think a declassified aerospace HUD crossed with a Linear-tier SaaS tool. Raw mechanical precision, not polished consumer softness. Density 5/10, Variance 8/10, Motion 6/10. Every element must feel like it was placed with intent — no decorative filler, no generic placeholders.

### Color Tokens (use exact hex values — no deviations)
```
--canvas:       #0A0A0A   /* primary background — CRT deactivated */
--surface:      #111111   /* card and container fill */
--surface-2:    #171717   /* elevated surface, input bg */
--border:       #1E1E1E   /* all structural 1px lines */
--border-hi:    #2A2A2A   /* hover / active border state */
--text-primary: #F0F0F0   /* primary text — white phosphor */
--text-muted:   #666666   /* secondary labels, metadata */
--text-dim:     #3D3D3D   /* disabled, placeholder */
--accent:       #FF4D1C   /* single accent — aviation orange-red */
--accent-dim:   #FF4D1C22 /* tinted bg for accent elements */
--success:      #00E5A0   /* approved, done states */
--success-dim:  #00E5A022
--warning:      #FFD600   /* caution states */
--warning-dim:  #FFD60022
--danger:       #FF3B30   /* error, failed states */
```

### Typography — IBM Plex Mono ONLY
Every character in this app is monospace. IBM Plex Mono is the single typeface — no mixing, no fallbacks. Import it from Google Fonts: weights 400, 500, 600, 700.

```
Display (job titles, screen headers):  IBM Plex Mono 700, uppercase, tracking 0.08em, 24-32px
Section labels:                        IBM Plex Mono 500, uppercase, tracking 0.12em, 10-11px, color: var(--text-muted)
Body / clip text:                      IBM Plex Mono 400, 14px, line-height 1.6
Scores / numbers:                      IBM Plex Mono 700, tabular-nums, 20-28px
Metadata (timestamps, durations):      IBM Plex Mono 400, 11px, color: var(--text-muted)
Buttons:                               IBM Plex Mono 600, uppercase, tracking 0.1em, 12-13px
```

BANNED: Inter, Roboto, system-ui, any sans-serif. Every fallback must be monospace.

### Borders & Corners
- All corners: `border-radius: 4px` maximum. Sharp, not round. Never rounded-full on containers.
- Buttons: `border-radius: 4px` — pill buttons are banned.
- Borders: `1px solid var(--border)` — no 2px, no colored borders except on active states.
- Active/focused borders: `1px solid var(--accent)`.
- Never box-shadow with color. The only allowed shadow: `0 0 0 1px var(--border)` for depth.

### Layout Rules
- CSS Grid over Flexbox wherever possible.
- Compartmentalized zones separated by 1px border lines — not whitespace gaps alone.
- Bimodal density: tightly packed data sections next to spacious header zones.
- Max content width on tablet/desktop: 480px centered (mobile-first product).
- Never use `h-screen`. Use `min-h-[100dvh]` for iOS Safari safety.
- Bottom nav height: 56px. Account for it with `padding-bottom: 56px` on all main scroll areas.

### Motion
- Spring physics only: `cubic-bezier(0.32, 0.72, 0, 1)` for entries, `cubic-bezier(0.4, 0, 0.2, 1)` for exits.
- Duration: 200ms for micro (button press), 350ms for component transitions, 500ms for page transitions.
- Staggered cascade for lists: each item delays by 40ms × index.
- Active/pressed state: `transform: scale(0.97)` — tactile push feedback.
- Animate ONLY `transform` and `opacity`. Never animate `height`, `width`, `top`, `left`.

### Global Texture
Apply a fixed noise overlay to the entire app: a `position: fixed; inset: 0; pointer-events: none; z-index: 9999` pseudo-element with an SVG noise filter at `opacity: 0.035`. This adds physical grain unifying all surfaces.

### Anti-Pattern Enforcement — NEVER DO THESE
- No emoji anywhere in the UI
- No rounded pill buttons or rounded-full containers  
- No neon glow shadows or colored drop shadows
- No gradient text on headers
- No three equal columns side-by-side
- No circular loading spinners — skeletal loaders only
- No "Elevate", "Seamless", "Unlock", "Next-Gen" copy
- No generic placeholder names ("John Doe", "Acme Corp")
- No Inter font, ever
- No pure `#000000` black — use `#0A0A0A`
- No centered hero layouts
- No sticky nav glued to the top edge — float it with padding

---

## COMPONENT LIBRARY — BUILD THESE FIRST

### `<TerminalBadge>` — Section label
```
Uppercase IBM Plex Mono 500 10px tracking-[0.12em] color text-muted
Optionally preceded by a 4px × 4px square dot in accent color
Used to label every section: "// PLATFORMS", "// NICHE", etc.
```

### `<ScorePill>` — Platform score display
```
Container: bg surface-2, border border, padding 6px 10px, radius 4px
Format: "TK 94" | "IG 87" | "YT 78" in IBM Plex Mono 700 12px
Color rules:
  ≥90: color success, border success/30
  ≥75: color warning, border warning/30  
  <75: color text-muted, border border
```

### `<HookBar>` — Hook score visualization
```
Full-width track: height 2px, bg border
Fill: width = (score/100)%, transition width 600ms spring
Fill color: ≥90 → success | ≥75 → warning | else → text-muted
Score number right-aligned in IBM Plex Mono 700
Label: "HOOK" in TerminalBadge style left-aligned
```

### `<WaveformViz>` — Clip waveform
```
Height 48px, full width
SVG path drawing a randomized-but-plausible audio waveform
Bars: 60-80 thin vertical lines (1px wide, 2px gap)
Inactive color: #2A2A2A
Active/playing fill: #FF4D1C
Clip region highlight: accent-dim background band over the clip range
```

### `<StatusDot>` — Async status indicator
```
6px × 6px circle, no border-radius override needed (this is the ONE exception)
queued/pending: color text-dim, pulse animation (opacity 0.4→1 loop, 2s)
active/processing: color accent, fast pulse (1s)
done/approved: color success, static
failed/skipped: color danger, static
```

### `<ClipCard>` — Core review card
Double-bezel architecture (outer shell → inner core):
```
Outer shell: bg surface, border 1px border, radius 4px, padding 1px
Inner: bg canvas, padding 16px

Sections from top to bottom, separated by 1px border lines:
1. WaveformViz — 48px tall, padding 12px 16px
2. [divider: 1px border]
3. Metadata row: start→end timestamp LEFT, duration badge RIGHT — both text-muted 11px
4. [divider]
5. Score row: three ScorePill components spaced evenly
6. [divider]
7. HookBar — full width with label and score
8. [divider]
9. Hook text: italic IBM Plex Mono 400 13px, 2 lines max, text-primary
10. Reason text: IBM Plex Mono 400 11px text-muted, 1 line, truncated
11. [divider]
12. Action row: [✕ SKIP] [✎ EDIT] [✓ APPROVE] — equal width, 40px height buttons
    ✕: ghost, danger on hover
    ✎: ghost, text-muted
    ✓: bg accent, text canvas
    Active state: scale(0.97) spring

Card border states:
- Default: border (#1E1E1E)
- Approved: border success, left 3px solid success accent bar
- Skipped: border border, opacity 0.4
- Hover: border border-hi
```

### `<StepIndicator>` — Pipeline progress
```
4 steps laid out vertically, each row:
  [STATUS_GLYPH] [STEP_LABEL_UPPERCASE] [ELAPSED_OR_DOTS]

STATUS_GLYPH states:
  waiting:  "○" text-dim
  active:   "◉" text accent, infinite rotation OR dots cycling
  done:     "●" text success
  failed:   "✕" text danger

Connecting line between steps: 1px dashed border, left-aligned at glyph center
Active step: entire row background surface-2, left 2px solid accent
```

---

## SCREENS

### 1 — AUTH SCREEN (shown to logged-out users only)
```
Full screen canvas (#0A0A0A)
Centered column, max-width 360px

Top: "CLIPOS" in IBM Plex Mono 700 28px uppercase tracking-widest
     Subline: "// AI CLIP GENERATOR" in text-muted 11px

Noise texture overlay active

Auth card:
  bg surface, border 1px border, radius 4px, padding 32px 24px

  Section label: "// SIGN IN OR CREATE ACCOUNT"
  Supabase Auth UI component with custom CSS overrides:
    - Inputs: bg surface-2, border border, radius 4px, font IBM Plex Mono
    - Buttons: bg accent, color canvas, radius 4px, uppercase, IBM Plex Mono 600
    - Links: color accent, no underline
    - Error text: color danger, IBM Plex Mono 12px
    - All labels: uppercase IBM Plex Mono 10px tracking-wide text-muted

Footer: "FREE TIER — 10 CLIPS/MONTH" in text-dim 10px, centered
```

---

### 2 — NEW SCREEN (Tab 1: + icon)
```
Screen header (not sticky):
  Left: "NEW CLIP" IBM Plex Mono 700 20px uppercase
  Right: usage badge — "07/10 USED" in ScorePill style, warning color if ≥8

─────────────────────────────
// URL INPUT
─────────────────────────────

Section label: "// SOURCE URL"

URL Input field:
  bg surface-2
  border 1px border → accent on focus
  radius 4px
  padding 14px 16px
  placeholder: "PASTE YOUTUBE, SPOTIFY OR PODCAST URL"
  IBM Plex Mono 400 14px
  On paste: brief accent border flash (150ms) + scale(1.01) spring

Below input, conditionally: URL preview chip when URL is detected
  Icon based on domain (▶ YouTube, ♪ Spotify, 📻 podcast)
  Domain label + "DETECTED" in success color
  Animated in with slide-down 250ms

─────────────────────────────
// PLATFORMS
─────────────────────────────

Section label: "// PLATFORMS" with StatusDot active (accent pulse)

Three toggle controls in a 3-column grid:
  Each: 1px border, 40px height, radius 4px, cursor pointer
  Label: platform glyph + name (♪ TIKTOK | ◎ REELS | ▶ SHORTS) IBM Plex Mono 600 12px uppercase
  
  Unselected: bg surface, text text-muted, border border
  Selected: bg accent-dim, text accent, border accent, left 2px solid accent
  
  Tap: scale(0.96) 150ms spring → settle
  Multi-select allowed

─────────────────────────────
// NICHE
─────────────────────────────

Section label: "// NICHE"

8-item grid (4 × 2):
  BUSINESS | FINANCE | FITNESS | TECH
  COMEDY | TRUE CRIME | COOKING | EDUCATION

Each pill:
  border 1px border, radius 4px, padding 10px 14px
  IBM Plex Mono 500 12px uppercase tracking-[0.08em]
  
  Unselected: bg surface, text text-muted
  Selected: bg surface-2, text text-primary, border border-hi, 
            left 2px solid accent

─────────────────────────────
// CAPTION STYLE
─────────────────────────────

Section label: "// CAPTION STYLE"

2 × 2 grid of style cards, each 100px tall:
  
  [BOLD WORD]
    - visual: thick white word in center of dark mini-screen
    - border accent when selected
  
  [SUBTITLE PILL]  
    - visual: small pill shape at bottom of mini-screen
    - border accent when selected
  
  [EMPHASIS POP]
    - visual: word in accent orange-red, slightly large
    - border accent when selected
  
  [MINIMAL]
    - visual: tiny lowercase white text bottom-left
    - border accent when selected

  Each card: bg surface, border border, radius 4px, padding 8px
  Card label: IBM Plex Mono 600 10px uppercase tracking-wide, bottom of card
  Selected: border accent, top 2px solid accent, bg accent-dim

─────────────────────────────
// GENERATE CTA
─────────────────────────────

Full-width button:
  bg: accent (#FF4D1C) when enabled, surface-2 when disabled
  text: canvas (#0A0A0A) when enabled, text-dim when disabled
  label: "GENERATE CLIPS →" IBM Plex Mono 700 13px uppercase tracking-[0.1em]
  radius: 4px, height: 52px
  
  Disabled until URL is pasted AND at least one platform selected
  
  Active/press: scale(0.97) spring 150ms
  Loading state: replace label with cycling dots "QUEUEING..." then navigate

Secondary button below:
  ghost, text text-muted, border border
  "TRY WITH EXAMPLE PODCAST"
  IBM Plex Mono 500 11px uppercase
  On click: prefills URL with a real podcast episode
```

---

### 3 — PROCESSING SCREEN (appears after generate, before clips)
```
Full-screen overlay (or dedicated route): bg canvas

Top: "CLIPOS" wordmark small, text-muted

Center column:

  Large ✂ character:
    IBM Plex Mono 700 80px, color accent
    Slow continuous rotation: 360deg over 4s, linear, infinite
    
  Job title (URL domain) in text-muted 12px uppercase

  Spacer

  Pipeline steps (StepIndicator component, 4 steps):
    STEP 1: "DOWNLOADING SOURCE"
    STEP 2: "TRANSCRIBING AUDIO"  
    STEP 3: "SCORING CLIPS WITH AI"
    STEP 4: "RENDERING VIDEOS"

  Each active step shows cycling ASCII chars: | / — \ at 150ms interval
  
  Elapsed time counter: IBM Plex Mono 400 11px text-muted
  "01:24 ELAPSED" updated every second

CRT scanline effect on this screen only:
  Fixed pseudo-element, repeating-linear-gradient(
    0deg, transparent 0px, transparent 2px, 
    rgba(255,255,255,0.015) 2px, rgba(255,255,255,0.015) 4px
  )

Bottom: "RESULTS APPEAR AUTOMATICALLY — STAY ON THIS SCREEN" text-dim 10px uppercase

Supabase Realtime subscription on jobs table:
  Update StepIndicator in real-time as job.progress_step changes
  When status === 'done': 
    all steps show ● success
    pause 600ms  
    navigate to Clips tab with spring slide-up transition
  When status === 'failed':
    current step shows ✕ danger
    show error message: job.error in danger color
    show retry option
```

---

### 4 — CLIPS SCREEN (Tab 2: ✂ icon)
```
Screen header:
  Left: "CLIPS" IBM Plex Mono 700 20px uppercase
  Right: job selector if multiple jobs — compact dropdown

─────────────────────────────
Platform filter bar (sticky, bg canvas + bottom 1px border):
  4 tabs: ALL | ♪ TIKTOK | ◎ REELS | ▶ SHORTS
  IBM Plex Mono 600 11px uppercase
  Active tab: text accent, bottom 2px solid accent, bg surface
  Inactive: text text-muted, transparent bg
  Switching tab: clips re-sort by that platform's score with stagger animation
  
─────────────────────────────
Empty state (when no clips yet):
  Centered column:
  "[ NO CLIPS YET ]" IBM Plex Mono 500 14px text-muted
  "SUBMIT A URL FROM THE NEW TAB" text-dim 11px
  
─────────────────────────────
Clip list:
  Vertical stack, gap 1px (border-separated)
  No card drop shadows
  
  Each ClipCard (see component spec above) staggered in:
    index × 40ms delay, translate-y-4 → translate-y-0 + opacity-0 → 1, 400ms spring

─────────────────────────────
Swipe gesture tracking:
  Track touchstart → touchend on each card
  Swipe right (deltaX > 80px): approve_clip + record swipe_duration_ms
  Swipe left (deltaX < -80px): skip_clip + record swipe_duration_ms  
  During swipe: card translates with finger, slight rotation ±4deg
  Approve: card slides right + green flash + StasusDot success
  Skip: card slides left + dims to opacity 0.3

─────────────────────────────
Approved banner (appears after first approval):
  Fixed bottom of scroll area, above bottom nav
  bg success-dim, border success, radius 4px, padding 12px 16px
  "N CLIPS APPROVED → VIEW QUEUE" IBM Plex Mono 600 12px success
  Tap navigates to Queue tab
  Animate in: slide up from bottom 300ms spring

─────────────────────────────
// EDIT BOTTOM SHEET

Triggered by ✎ button on any clip card.
Spring animation: slides up from bottom, duration 350ms cubic-bezier(0.32,0.72,0,1)
Backdrop: bg black/60, tap to dismiss
Sheet itself: bg surface, border-top border, radius 4px 4px 0 0, padding 24px 16px

Content:
  Handle bar: 32px × 3px, bg border, radius 2px, centered top, margin-bottom 20px

  Section: "// AI HOOK REWRITES"
  3 rewrite options as selectable rows:
    Each: border border, radius 4px, padding 12px, margin-bottom 8px
    IBM Plex Mono 400 13px italic text-primary
    Tap to select: border accent, bg accent-dim
    Small "OPTION A/B/C" label in text-muted 10px uppercase above each

  Section: "// CAPTION EDITOR"
  Platform tabs: TIKTOK | REELS | SHORTS (same tab style as main filter)
  Textarea per platform:
    bg surface-2, border border, radius 4px, padding 12px
    IBM Plex Mono 400 13px, min-height 80px
    Character count: right-aligned below, text-dim 10px

  Full-width save button:
    "SAVE CHANGES" — accent bg style
    Saves updated caption to local state + API
```

---

### 5 — QUEUE SCREEN (Tab 3: ▶ icon + badge count)
```
Screen header:
  Left: "QUEUE" IBM Plex Mono 700 20px uppercase
  Right: "PUBLISH ALL" button — ghost style, accent text

─────────────────────────────
Empty state:
  "[ QUEUE EMPTY ]" text-muted
  "APPROVE CLIPS TO ADD THEM HERE" text-dim 11px

─────────────────────────────
Approved clip list:
  Each row: 1px border bottom, padding 16px 0
  
  Left column (flex-1):
    Platform glyph + duration in text-muted 11px
    Hook text: IBM Plex Mono 400 13px text-primary, 1 line truncated
    Status: StatusDot + status label ("PENDING" | "POSTING" | "POSTED")
  
  Right column:
    Schedule time: minimal dropdown (bg surface-2, border, radius 4px, IBM Plex Mono 12px)
    "POST →" button: 80px wide, height 32px, radius 4px
      - Pending: bg surface, border accent, text accent
      - Posting: bg accent-dim, text accent, disabled
      - Posted: bg success-dim, text success, border success

─────────────────────────────
Earnings estimate section (shown when at least 1 clip posted):
  Section label: "// ESTIMATED REACH"
  3-column grid: TK | IG | YT
  Each: estimated view range in IBM Plex Mono 700 20px text-primary
        platform label text-muted 10px
  
  Disclaimer: "ESTIMATES BASED ON NICHE AVERAGES. ACTUAL RESULTS VARY."
  IBM Plex Mono 400 10px text-dim, centered
```

---

### 6 — PROFILE SCREEN (Tab 4: person icon — optional)
```
Screen header: "PROFILE" IBM Plex Mono 700 20px uppercase

─────────────────────────────
// TASTE PROFILE

Section label: "// YOUR TASTE PROFILE"

Stats grid (2 × 2):
  TOTAL SWIPES | AVG DECISION TIME
  TOP HOOK TYPE | PREFERRED LENGTH
  Each: IBM Plex Mono 700 24px value + IBM Plex Mono 400 10px text-muted label

Pattern list:
  Each pattern string in a row with left 2px accent bar
  IBM Plex Mono 400 13px text-primary

─────────────────────────────
// USAGE

Section label: "// USAGE — MAY 2026"

Usage bar:
  Track: full width, 4px height, bg surface-2, radius 2px
  Fill: width = (used/limit)%, color accent if <80%, warning if ≥80%, danger if at limit
  Labels: "N / LIMIT CLIPS" right-aligned IBM Plex Mono 400 11px text-muted

Upgrade prompt (if on free tier):
  bg surface, border border, radius 4px, padding 16px
  "UPGRADE FOR 500 CLIPS/MONTH" IBM Plex Mono 600 13px accent
  "PRO — $X/MONTH" secondary line text-muted

─────────────────────────────
// ACCOUNT

Sign out button: ghost, danger text on hover, IBM Plex Mono 12px uppercase
```

---

## BOTTOM NAVIGATION
```
Fixed bottom, width 100%, height 56px
bg canvas, border-top 1px border
Padding-bottom: env(safe-area-inset-bottom) for iPhone notch

4 tabs equally spaced:
  Tab 1: + icon + "NEW" label
  Tab 2: ✂ icon + "CLIPS" label + badge (pending clips count)
  Tab 3: ▶ icon + "QUEUE" label + badge (approved count)
  Tab 4: person icon + "PROFILE" label

Each tab:
  Icon: 18px, IBM Plex Mono glyph or SVG
  Label: IBM Plex Mono 500 9px uppercase, tracking-widest
  
  Inactive: text text-dim, no background
  Active: text accent, top 2px solid accent, bg surface
  
  Tap: scale(0.90) 100ms spring → settle to 1.0
  
Badge:
  4px × 4px square (NOT circle — brutalist), bg accent, no text
  Positioned top-right of icon, offset 2px
```

---

## API INTEGRATION

### Environment variables required in Lovable:
```
VITE_SUPABASE_URL=
VITE_SUPABASE_ANON_KEY=
VITE_API_URL=
```

### Supabase client (`src/lib/supabase.ts`):
```typescript
import { createClient } from '@supabase/supabase-js'
export const supabase = createClient(
  import.meta.env.VITE_SUPABASE_URL,
  import.meta.env.VITE_SUPABASE_ANON_KEY
)
```

### API helper (`src/lib/api.ts`):
```typescript
const API = import.meta.env.VITE_API_URL

async function call(path: string, options: RequestInit = {}) {
  const { data: { session } } = await supabase.auth.getSession()
  const res = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${session?.access_token}`,
      ...options.headers,
    },
  })
  if (!res.ok) { const e = await res.json(); throw new Error(e.error) }
  return res.json()
}

export const processUrl = (url: string, platforms: string[], niche: string, captionStyle: string) =>
  call('/api/process', { method: 'POST', body: JSON.stringify({ url, platforms, niche, caption_style: captionStyle }) })

export const getJob = (id: string) => call(`/api/jobs/${id}`)
export const listJobs = () => call('/api/jobs')
export const approveClip = (id: string, ms: number) => call(`/api/clips/${id}/approve`, { method: 'POST', body: JSON.stringify({ swipe_duration_ms: ms }) })
export const skipClip = (id: string, ms: number) => call(`/api/clips/${id}/skip`, { method: 'POST', body: JSON.stringify({ swipe_duration_ms: ms }) })
export const rerenderClip = (id: string, style: string) => call(`/api/clips/${id}/rerender`, { method: 'POST', body: JSON.stringify({ caption_style: style }) })
export const getTasteProfile = () => call('/api/users/taste-profile')
export const getUsage = () => call('/api/users/usage')
```

### Realtime job subscription (`src/hooks/useJob.ts`):
```typescript
export function useJob(jobId: string | null) {
  const [job, setJob] = useState(null)

  useEffect(() => {
    if (!jobId) return
    getJob(jobId).then(setJob)

    const channel = supabase
      .channel(`job-${jobId}`)
      .on('postgres_changes', {
        event: 'UPDATE', schema: 'public', table: 'jobs', filter: `id=eq.${jobId}`
      }, (payload) => setJob(payload.new))
      .subscribe()

    return () => { supabase.removeChannel(channel) }
  }, [jobId])

  return job
}
```

### Authentication guard:
Wrap the entire app in an auth check. Unauthenticated users see only the Auth screen. Use `supabase.auth.onAuthStateChange` to reactively switch between auth and app views.

---

## STARTING POINT

Build these screens with full mock data first — no API calls needed:
1. **New screen** — fully interactive form with all fields, validation, CTA logic
2. **Processing screen** — animated with fake step progression (auto-advance every 2s for demo)
3. **Clips screen** — 6 mock ClipCards with all fields populated, working swipe gestures
4. **Bottom nav** — working tab switching with route state

The mock clips data should include realistic-looking hook texts like:
- "The reason 90% of people fail at this isn't what you think"
- "I turned $200 into $14,000 in 6 weeks — here's the exact system"
- "Nobody tells you this about starting a business in your 20s"

Use plausible timestamps (e.g., 02:14 → 02:47, 08:33 → 09:11) and scores that vary (tiktok 91, reels 78, shorts 83 etc.)

---

Start with the New screen and Clips screen. Both must be pixel-complete before moving to Queue and Profile.
