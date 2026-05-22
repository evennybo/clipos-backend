import json
import logging
from anthropic import AsyncAnthropic
from backend.core.config import get_settings
from backend.models.schemas import ScoringResponse, ScoredClip
from backend.services.transcription import build_transcript_for_scoring

logger = logging.getLogger(__name__)

SCORING_SYSTEM_PROMPT = """You are an expert short-form video editor who has studied
thousands of viral clips across TikTok, Instagram Reels, and YouTube Shorts.

Given a transcript with word-level timestamps, identify the 8-12 best clip candidates.

For each clip score 0-100 per platform:

TIKTOK: Hook in first 1.5s, ideal 21-34s or 55-60s,
emotional resonance, rewatchability

REELS: Hook in first 2s, ideal 15-30s, aesthetic
narrative arc, visual-first storytelling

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
}"""


async def score_transcript(job_id: str, transcript: dict, niche: str) -> list[ScoredClip]:
    """
    Send transcript to Claude API and return scored clip candidates.
    Called exactly once per job — never call again for rerenders.
    """
    settings = get_settings()
    client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    transcript_text = build_transcript_for_scoring(transcript)
    duration = transcript.get("duration", 0)

    user_prompt = f"""Niche: {niche}
Total duration: {int(duration)}s

Transcript:
{transcript_text}

Find the 8-12 best clip candidates. Focus on moments with strong hooks,
complete thoughts, and high engagement potential for this niche."""

    logger.info(f"[{job_id}] Calling Claude API for scoring")

    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=4000,
        system=SCORING_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_prompt}],
    )

    raw = response.content[0].text.strip()

    # Strip any accidental markdown fences
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    raw = raw.strip()

    try:
        data = json.loads(raw)
        result = ScoringResponse(**data)
        logger.info(f"[{job_id}] Claude returned {len(result.clips)} clips")
        return result.clips
    except (json.JSONDecodeError, Exception) as e:
        logger.error(f"[{job_id}] Failed to parse Claude response: {e}\nRaw: {raw[:500]}")
        raise RuntimeError(f"Claude scoring parse error: {e}")


async def generate_captions(
    job_id: str,
    clip: ScoredClip,
    niche: str,
) -> dict[str, str]:
    """
    Generate platform-specific captions for a clip.
    Returns { tiktok, reels, shorts } caption strings.
    """
    settings = get_settings()
    client = AsyncAnthropic(api_key=settings.anthropic_api_key)

    prompt = f"""Generate platform-specific captions for this short-form clip.

Niche: {niche}
Clip transcript: "{clip.transcript_excerpt}"
Hook: "{clip.hook_text}"

Return ONLY JSON:
{{
  "tiktok": "casual 1-3 lines, emoji ok, 3-5 hashtags, ends with CTA",
  "reels": "aesthetic, line breaks as design, 8-12 hashtags at end",
  "shorts": "descriptive title-style, 2-3 hashtags max"
}}"""

    response = await client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )

    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    try:
        return json.loads(raw.strip())
    except json.JSONDecodeError:
        return {
            "tiktok": f"{clip.hook_text} #{niche.lower()}",
            "reels": f"{clip.hook_text}\n\n#{niche.lower()}",
            "shorts": clip.hook_text,
        }
