from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from backend.core.config import get_settings
from backend.routers import process, jobs, clips, users
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()

app = FastAPI(
    title="ClipOS API",
    description="Short-form clip generation backend",
    version="0.1.0",
    docs_url="/docs" if settings.environment == "development" else None,
)

# ── CORS — allow Lovable frontend ─────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        settings.frontend_url,
        "http://localhost:3000",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(process.router, prefix="/api", tags=["Process"])
app.include_router(jobs.router, prefix="/api", tags=["Jobs"])
app.include_router(clips.router, prefix="/api", tags=["Clips"])
app.include_router(users.router, prefix="/api", tags=["Users"])


# ── Global error handler ──────────────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "code": "INTERNAL_ERROR"},
    )


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "service": "clipos-api"}


@app.get("/")
async def root():
    return {"message": "ClipOS API", "docs": "/docs"}
