from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timezone
from backend.core.auth import verify_jwt, get_user_id
from backend.core.supabase import get_db
from backend.models.schemas import ApproveClipRequest, SkipClipRequest, RerenderRequest
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


def _get_clip_or_404(clip_id: str, user_id: str, db):
    clip = db.table("clips").select("*").eq("id", clip_id).eq(
        "user_id", user_id
    ).single().execute()
    if not clip.data:
        raise HTTPException(
            status_code=404,
            detail={"error": "Clip not found", "code": "NOT_FOUND"},
        )
    return clip.data


@router.post("/clips/{clip_id}/approve")
async def approve_clip(
    clip_id: str,
    body: ApproveClipRequest,
    payload: dict = Depends(verify_jwt),
    db=Depends(get_db),
):
    user_id = get_user_id(payload)
    _get_clip_or_404(clip_id, user_id, db)

    update = {
        "status": "approved",
        "approved_at": datetime.now(timezone.utc).isoformat(),
    }
    if body.swipe_duration_ms:
        update["swipe_duration_ms"] = body.swipe_duration_ms

    db.table("clips").update(update).eq("id", clip_id).execute()

    # Update taste profile async
    if body.swipe_duration_ms:
        await _update_taste_profile(user_id, "approve", body.swipe_duration_ms, db)

    logger.info(f"Clip {clip_id} approved by {user_id}")
    return {"ok": True}


@router.post("/clips/{clip_id}/skip")
async def skip_clip(
    clip_id: str,
    body: SkipClipRequest,
    payload: dict = Depends(verify_jwt),
    db=Depends(get_db),
):
    user_id = get_user_id(payload)
    _get_clip_or_404(clip_id, user_id, db)

    update = {"status": "skipped"}
    if body.swipe_duration_ms:
        update["swipe_duration_ms"] = body.swipe_duration_ms

    db.table("clips").update(update).eq("id", clip_id).execute()

    if body.swipe_duration_ms:
        await _update_taste_profile(user_id, "skip", body.swipe_duration_ms, db)

    return {"ok": True}


@router.post("/clips/{clip_id}/rerender")
async def rerender_clip(
    clip_id: str,
    body: RerenderRequest,
    payload: dict = Depends(verify_jwt),
    db=Depends(get_db),
):
    """
    Re-render a clip with a different caption style.
    Runs synchronously for now (fast enough for single clip).
    """
    import asyncio
    from backend.services.clip_extractor import extract_clip, burn_captions
    from backend.models.schemas import ScoredClip
    from pathlib import Path

    user_id = get_user_id(payload)
    clip = _get_clip_or_404(clip_id, user_id, db)

    job = db.table("jobs").select(
        "source_file_path,transcript,caption_style"
    ).eq("id", clip["job_id"]).single().execute()

    source_path = job.data.get("source_file_path")
    transcript = job.data.get("transcript", {})

    if not source_path or not Path(source_path).exists():
        raise HTTPException(
            status_code=409,
            detail={"error": "Source file no longer available for re-render", "code": "SOURCE_EXPIRED"},
        )

    scored = ScoredClip(
        start_s=clip["start_seconds"],
        end_s=clip["end_seconds"],
        transcript_excerpt=clip["transcript_excerpt"] or "",
        hook_text=clip["hook_text"] or "",
        hook_score=clip["hook_score"] or 0,
        tiktok_score=clip["tiktok_score"] or 0,
        reels_score=clip["reels_score"] or 0,
        shorts_score=clip["shorts_score"] or 0,
        reason=clip["reason"] or "",
    )

    new_path = await extract_clip(
        clip["job_id"], 99, source_path, scored,
        body.caption_style, transcript.get("words", [])
    )

    # Re-upload
    file_storage_path = f"{clip['job_id']}/{clip_id}__{body.caption_style}.mp4"
    supabase = db
    with open(new_path, "rb") as f:
        supabase.storage.from_("clips").upload(
            file_storage_path, f.read(), {"content-type": "video/mp4", "upsert": "true"}
        )

    signed = supabase.storage.from_("clips").create_signed_url(file_storage_path, 86400)
    file_url = signed["signedURL"]

    db.table("clips").update({
        "caption_style": body.caption_style,
        "file_url": file_url,
        "file_path": file_storage_path,
    }).eq("id", clip_id).execute()

    return {"file_url": file_url}


async def _update_taste_profile(user_id: str, action: str, swipe_ms: int, db):
    """Update rolling taste profile stats after each swipe."""
    try:
        existing = db.table("taste_profiles").select("*").eq(
            "user_id", user_id
        ).execute()

        if existing.data:
            p = existing.data[0]
            total = p["total_swipes"] + 1
            avg_ms = int(((p["avg_swipe_ms"] or swipe_ms) * (total - 1) + swipe_ms) / total)
            db.table("taste_profiles").update({
                "total_swipes": total,
                "avg_swipe_ms": avg_ms,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }).eq("user_id", user_id).execute()
        else:
            db.table("taste_profiles").insert({
                "user_id": user_id,
                "total_swipes": 1,
                "avg_swipe_ms": swipe_ms,
                "hook_type_scores": {},
                "top_patterns": [],
            }).execute()
    except Exception as e:
        logger.warning(f"Taste profile update failed: {e}")
