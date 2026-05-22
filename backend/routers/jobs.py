from fastapi import APIRouter, Depends, HTTPException
from backend.core.auth import verify_jwt, get_user_id
from backend.core.supabase import get_db
from backend.models.schemas import JobResponse

router = APIRouter()


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job(
    job_id: str,
    payload: dict = Depends(verify_jwt),
    db=Depends(get_db),
):
    user_id = get_user_id(payload)

    job = db.table("jobs").select("*").eq("id", job_id).eq(
        "user_id", user_id
    ).single().execute()

    if not job.data:
        raise HTTPException(
            status_code=404,
            detail={"error": "Job not found", "code": "NOT_FOUND"},
        )

    clips = []
    if job.data["status"] == "done":
        clips_result = db.table("clips").select("*").eq(
            "job_id", job_id
        ).order("tiktok_score", desc=True).execute()
        clips = clips_result.data or []

    return JobResponse(
        id=job.data["id"],
        status=job.data["status"],
        progress_step=job.data["progress_step"],
        error=job.data.get("error"),
        clips=clips,
    )


@router.get("/jobs")
async def list_jobs(
    payload: dict = Depends(verify_jwt),
    db=Depends(get_db),
):
    user_id = get_user_id(payload)

    jobs = db.table("jobs").select(
        "id,status,progress_step,url,niche,platforms,created_at,duration_seconds"
    ).eq("user_id", user_id).order("created_at", desc=True).limit(20).execute()

    return {"jobs": jobs.data or []}
