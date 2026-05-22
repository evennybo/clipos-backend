from fastapi import APIRouter, Depends, HTTPException
from datetime import datetime, timezone
from backend.core.auth import verify_jwt, get_user_id
from backend.core.supabase import get_db
from backend.core.config import get_settings
from backend.models.schemas import ProcessRequest, ProcessResponse
from backend.tasks.pipeline import start_pipeline
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


@router.post("/process", response_model=ProcessResponse)
async def process_url(
    body: ProcessRequest,
    payload: dict = Depends(verify_jwt),
    db=Depends(get_db),
):
    settings = get_settings()
    user_id = get_user_id(payload)
    month = datetime.now(timezone.utc).strftime("%Y-%m")

    # ── Check usage limits ─────────────────────────────────────────────────────
    usage = db.table("usage").select("clips_generated").eq(
        "user_id", user_id
    ).eq("month", month).execute()

    current_usage = usage.data[0]["clips_generated"] if usage.data else 0
    limit = settings.free_tier_clips_per_month  # TODO: check user tier

    if current_usage >= limit:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Monthly clip limit reached. Upgrade to generate more.",
                "code": "LIMIT_REACHED",
                "limit": limit,
                "used": current_usage,
            },
        )

    # ── Validate URL ───────────────────────────────────────────────────────────
    if not body.url.startswith(("http://", "https://")):
        raise HTTPException(
            status_code=400,
            detail={"error": "URL must start with http:// or https://", "code": "INVALID_URL"},
        )

    # ── Create job in Supabase ─────────────────────────────────────────────────
    job = db.table("jobs").insert({
        "user_id": user_id,
        "url": body.url,
        "platforms": body.platforms,
        "niche": body.niche,
        "caption_style": body.caption_style,
        "status": "queued",
        "progress_step": 0,
    }).execute()

    job_id = job.data[0]["id"]
    logger.info(f"[{job_id}] Job created for user {user_id}")

    # ── Upsert usage counter ───────────────────────────────────────────────────
    db.table("usage").upsert({
        "user_id": user_id,
        "month": month,
        "clips_generated": current_usage + 1,
    }, on_conflict="user_id,month").execute()

    # ── Kick off pipeline (async, returns immediately) ─────────────────────────
    start_pipeline(job_id)

    return ProcessResponse(job_id=job_id)
