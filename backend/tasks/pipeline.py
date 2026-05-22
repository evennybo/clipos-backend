import logging
from celery import Celery, chain
from backend.core.config import get_settings
from backend.core.supabase import get_supabase

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Celery app ─────────────────────────────────────────────────────────────────
celery_app = Celery(
    "clipos",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
)


def _update_job(job_id: str, **fields):
    """Helper: update job row in Supabase."""
    from datetime import datetime, timezone
    db = get_supabase()
    db.table("jobs").update({
        **fields,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }).eq("id", job_id).execute()


# ── Task 1: Download ───────────────────────────────────────────────────────────
@celery_app.task(bind=True, max_retries=2, name="tasks.download")
def download_task(self, job_id: str):
    import asyncio
    from backend.services.ingestion import download_audio

    logger.info(f"[{job_id}] download_task started")
    _update_job(job_id, status="downloading", progress_step=1)

    try:
        db = get_supabase()
        job = db.table("jobs").select("url").eq("id", job_id).single().execute()
        url = job.data["url"]

        file_path, duration = asyncio.run(download_audio(job_id, url))
        _update_job(
            job_id,
            status="transcribing",
            progress_step=2,
            source_file_path=file_path,
            duration_seconds=duration,
        )
        return {"job_id": job_id, "file_path": file_path}

    except Exception as e:
        logger.error(f"[{job_id}] download_task failed: {e}")
        _update_job(job_id, status="failed", error=str(e))
        raise


# ── Task 2: Transcribe ─────────────────────────────────────────────────────────
@celery_app.task(bind=True, max_retries=1, name="tasks.transcribe")
def transcribe_task(self, prev_result: dict, job_id: str = None):
    import asyncio
    from backend.services.transcription import transcribe_audio

    job_id = job_id or prev_result.get("job_id")
    file_path = prev_result["file_path"]
    logger.info(f"[{job_id}] transcribe_task started")
    _update_job(job_id, status="transcribing", progress_step=2)

    try:
        transcript = asyncio.run(transcribe_audio(job_id, file_path))
        _update_job(
            job_id,
            status="scoring",
            progress_step=3,
            transcript=transcript,
        )
        return {"job_id": job_id, "file_path": file_path}

    except Exception as e:
        logger.error(f"[{job_id}] transcribe_task failed: {e}")
        _update_job(job_id, status="failed", error=str(e))
        raise


# ── Task 3: Score ──────────────────────────────────────────────────────────────
@celery_app.task(bind=True, max_retries=1, name="tasks.score")
def score_task(self, prev_result: dict, job_id: str = None):
    import asyncio
    from backend.services.clip_scorer import score_transcript, generate_captions

    job_id = job_id or prev_result.get("job_id")
    file_path = prev_result["file_path"]
    logger.info(f"[{job_id}] score_task started")
    _update_job(job_id, status="scoring", progress_step=3)

    try:
        db = get_supabase()
        job = db.table("jobs").select("transcript,niche,user_id,caption_style").eq("id", job_id).single().execute()
        transcript = job.data["transcript"]
        niche = job.data["niche"]
        user_id = job.data["user_id"]
        caption_style = job.data["caption_style"]

        scored_clips = asyncio.run(score_transcript(job_id, transcript, niche))

        # Store each clip + generate captions
        clip_ids = []
        for i, clip in enumerate(scored_clips):
            captions = asyncio.run(generate_captions(job_id, clip, niche))

            inserted = db.table("clips").insert({
                "job_id": job_id,
                "user_id": user_id,
                "start_seconds": clip.start_s,
                "end_seconds": clip.end_s,
                "duration_seconds": round(clip.end_s - clip.start_s, 1),
                "transcript_excerpt": clip.transcript_excerpt,
                "hook_text": clip.hook_text,
                "hook_score": clip.hook_score,
                "tiktok_score": clip.tiktok_score,
                "reels_score": clip.reels_score,
                "shorts_score": clip.shorts_score,
                "reason": clip.reason,
                "caption_style": caption_style,
                "caption_tiktok": captions.get("tiktok"),
                "caption_reels": captions.get("reels"),
                "caption_shorts": captions.get("shorts"),
                "status": "pending",
            }).execute()

            clip_ids.append(inserted.data[0]["id"])

        _update_job(job_id, status="extracting", progress_step=4)
        return {"job_id": job_id, "file_path": file_path, "clip_ids": clip_ids}

    except Exception as e:
        logger.error(f"[{job_id}] score_task failed: {e}")
        _update_job(job_id, status="failed", error=str(e))
        raise


# ── Task 4: Extract ────────────────────────────────────────────────────────────
@celery_app.task(bind=True, max_retries=1, name="tasks.extract")
def extract_task(self, prev_result: dict, job_id: str = None):
    import asyncio
    from backend.services.clip_extractor import extract_clip
    from backend.services.ingestion import cleanup_job_files

    job_id = job_id or prev_result.get("job_id")
    file_path = prev_result["file_path"]
    clip_ids = prev_result["clip_ids"]
    logger.info(f"[{job_id}] extract_task started for {len(clip_ids)} clips")
    _update_job(job_id, status="extracting", progress_step=4)

    try:
        db = get_supabase()
        job = db.table("jobs").select("transcript,caption_style").eq("id", job_id).single().execute()
        transcript = job.data["transcript"]
        caption_style = job.data["caption_style"]
        transcript_words = transcript.get("words", [])

        for i, clip_id in enumerate(clip_ids):
            clip_row = db.table("clips").select("*").eq("id", clip_id).single().execute()
            c = clip_row.data

            # Build a ScoredClip-like object for extractor
            from backend.models.schemas import ScoredClip
            scored = ScoredClip(
                start_s=c["start_seconds"],
                end_s=c["end_seconds"],
                transcript_excerpt=c["transcript_excerpt"] or "",
                hook_text=c["hook_text"] or "",
                hook_score=c["hook_score"] or 0,
                tiktok_score=c["tiktok_score"] or 0,
                reels_score=c["reels_score"] or 0,
                shorts_score=c["shorts_score"] or 0,
                reason=c["reason"] or "",
            )

            output_path = asyncio.run(extract_clip(
                job_id, i, file_path, scored, caption_style, transcript_words
            ))

            # Upload to Supabase Storage
            file_storage_path = f"{job_id}/{clip_id}.mp4"
            with open(output_path, "rb") as f:
                db.storage.from_("clips").upload(
                    file_storage_path, f.read(), {"content-type": "video/mp4"}
                )

            # Get signed URL (24hr expiry)
            signed = db.storage.from_("clips").create_signed_url(
                file_storage_path, 86400
            )
            file_url = signed["signedURL"]

            db.table("clips").update({
                "file_url": file_url,
                "file_path": file_storage_path,
            }).eq("id", clip_id).execute()

        _update_job(job_id, status="done", progress_step=4)
        cleanup_job_files(job_id)
        logger.info(f"[{job_id}] Pipeline complete")

    except Exception as e:
        logger.error(f"[{job_id}] extract_task failed: {e}")
        _update_job(job_id, status="failed", error=str(e))
        cleanup_job_files(job_id)
        raise


# ── Pipeline entry point ───────────────────────────────────────────────────────
def start_pipeline(job_id: str):
    """
    Kick off the full Celery task chain for a job.
    Called from the /api/process route after job is created in DB.
    """
    task_chain = chain(
        download_task.s(job_id),
        transcribe_task.s(job_id=job_id),
        score_task.s(job_id=job_id),
        extract_task.s(job_id=job_id),
    )
    task_chain.apply_async()
    logger.info(f"[{job_id}] Pipeline chain enqueued")
