from fastapi import APIRouter, Depends
from datetime import datetime, timezone
from backend.core.auth import verify_jwt, get_user_id
from backend.core.supabase import get_db
from backend.core.config import get_settings
from backend.models.schemas import TasteProfile, UsageResponse

router = APIRouter()


@router.get("/users/taste-profile", response_model=TasteProfile)
async def get_taste_profile(
    payload: dict = Depends(verify_jwt),
    db=Depends(get_db),
):
    user_id = get_user_id(payload)

    profile = db.table("taste_profiles").select("*").eq(
        "user_id", user_id
    ).execute()

    if not profile.data:
        return TasteProfile(
            total_swipes=0,
            avg_swipe_ms=None,
            hook_type_scores={},
            preferred_duration_range=None,
            top_patterns=[],
            niche=None,
        )

    p = profile.data[0]
    patterns = _compute_patterns(p)

    return TasteProfile(
        total_swipes=p["total_swipes"],
        avg_swipe_ms=p["avg_swipe_ms"],
        hook_type_scores=p["hook_type_scores"] or {},
        preferred_duration_range=p["preferred_duration_range"],
        top_patterns=patterns,
        niche=p.get("niche"),
    )


@router.get("/users/usage", response_model=UsageResponse)
async def get_usage(
    payload: dict = Depends(verify_jwt),
    db=Depends(get_db),
):
    settings = get_settings()
    user_id = get_user_id(payload)
    month = datetime.now(timezone.utc).strftime("%Y-%m")

    usage = db.table("usage").select("clips_generated").eq(
        "user_id", user_id
    ).eq("month", month).execute()

    generated = usage.data[0]["clips_generated"] if usage.data else 0

    return UsageResponse(
        clips_generated=generated,
        limit=settings.free_tier_clips_per_month,
        month=month,
    )


def _compute_patterns(profile: dict) -> list[str]:
    """Derive human-readable patterns from taste profile data."""
    patterns = []
    scores = profile.get("hook_type_scores", {}) or {}

    if scores.get("stat", 0) > 0.8:
        patterns.append("You approve stat-hooks 80%+ of the time")
    if scores.get("question", 0) > 0.7:
        patterns.append("Strong preference for question-based openers")
    if scores.get("story", 0) < 0.4:
        patterns.append("You tend to skip slow story builds")

    avg_ms = profile.get("avg_swipe_ms")
    if avg_ms and avg_ms < 800:
        patterns.append("Fast approver — high confidence in picks")
    elif avg_ms and avg_ms > 3000:
        patterns.append("Deliberate reviewer — you think before approving")

    dur = profile.get("preferred_duration_range")
    if dur:
        patterns.append(f"Preferred clip length: {dur[0]}–{dur[1]}s")

    return patterns or ["Swipe more clips to build your taste profile"]
