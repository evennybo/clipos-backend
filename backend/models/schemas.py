from pydantic import BaseModel, Field
from typing import Optional, List, Literal
from datetime import datetime


# ── Request bodies ─────────────────────────────────────────────────────────────

class ProcessRequest(BaseModel):
    url: str
    platforms: List[Literal["tiktok", "reels", "shorts"]] = ["tiktok", "reels", "shorts"]
    niche: str = "General"
    caption_style: Literal["bold", "pill", "pop", "minimal"] = "bold"


class ApproveClipRequest(BaseModel):
    swipe_duration_ms: Optional[int] = None


class SkipClipRequest(BaseModel):
    swipe_duration_ms: Optional[int] = None


class RerenderRequest(BaseModel):
    caption_style: Literal["bold", "pill", "pop", "minimal"]


# ── DB models ──────────────────────────────────────────────────────────────────

class Job(BaseModel):
    id: str
    user_id: str
    url: str
    platforms: List[str]
    niche: str
    caption_style: str
    status: Literal["queued", "downloading", "transcribing", "scoring", "extracting", "done", "failed"]
    progress_step: int = 0
    error: Optional[str] = None
    transcript: Optional[dict] = None
    duration_seconds: Optional[int] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class Clip(BaseModel):
    id: str
    job_id: str
    user_id: str
    start_seconds: float
    end_seconds: float
    duration_seconds: float
    transcript_excerpt: Optional[str] = None
    hook_text: Optional[str] = None
    hook_score: Optional[int] = None
    tiktok_score: Optional[int] = None
    reels_score: Optional[int] = None
    shorts_score: Optional[int] = None
    reason: Optional[str] = None
    caption_style: str = "bold"
    caption_tiktok: Optional[str] = None
    caption_reels: Optional[str] = None
    caption_shorts: Optional[str] = None
    file_url: Optional[str] = None
    status: Literal["pending", "approved", "skipped", "exported", "posted"] = "pending"
    swipe_duration_ms: Optional[int] = None
    created_at: Optional[datetime] = None


# ── Claude API scoring output ──────────────────────────────────────────────────

class ScoredClip(BaseModel):
    start_s: float
    end_s: float
    transcript_excerpt: str
    hook_text: str
    hook_score: int = Field(ge=0, le=100)
    tiktok_score: int = Field(ge=0, le=100)
    reels_score: int = Field(ge=0, le=100)
    shorts_score: int = Field(ge=0, le=100)
    reason: str


class ScoringResponse(BaseModel):
    clips: List[ScoredClip]


# ── API responses ──────────────────────────────────────────────────────────────

class ProcessResponse(BaseModel):
    job_id: str


class JobResponse(BaseModel):
    id: str
    status: str
    progress_step: int
    error: Optional[str] = None
    clips: List[dict] = []


class TasteProfile(BaseModel):
    total_swipes: int
    avg_swipe_ms: Optional[int]
    hook_type_scores: dict
    preferred_duration_range: Optional[List[int]]
    top_patterns: List[str]
    niche: Optional[str]


class UsageResponse(BaseModel):
    clips_generated: int
    limit: int
    month: str


class ErrorResponse(BaseModel):
    error: str
    code: str
