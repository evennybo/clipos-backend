import asyncio
import subprocess
import os
import logging
from pathlib import Path
from backend.core.config import get_settings

logger = logging.getLogger(__name__)
TMP_DIR = Path("/tmp/clipos")
TMP_DIR.mkdir(exist_ok=True)


async def download_audio(job_id: str, url: str) -> tuple[str, int]:
    """
    Download audio from URL using yt-dlp.
    Returns (file_path, duration_seconds).
    Runs in executor so it never blocks the event loop.
    """
    settings = get_settings()
    output_path = str(TMP_DIR / f"{job_id}.%(ext)s")
    final_path = str(TMP_DIR / f"{job_id}.mp3")

    cmd = [
        "yt-dlp",
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "0",
        "--output", output_path,
        "--no-playlist",
        "--max-filesize", "500m",
        "--socket-timeout", "30",
        url,
    ]

    logger.info(f"[{job_id}] Starting download: {url}")

    loop = asyncio.get_event_loop()
    try:
        result = await loop.run_in_executor(
            None,
            lambda: subprocess.run(cmd, capture_output=True, text=True, timeout=300),
        )

        if result.returncode != 0:
            raise RuntimeError(f"yt-dlp failed: {result.stderr[:500]}")

        if not os.path.exists(final_path):
            # Try to find whatever file was downloaded
            candidates = list(TMP_DIR.glob(f"{job_id}.*"))
            if not candidates:
                raise RuntimeError("Download completed but no file found")
            final_path = str(candidates[0])

        duration = await get_audio_duration(final_path)

        if duration > settings.max_audio_duration_seconds:
            os.remove(final_path)
            raise ValueError(
                f"Audio too long: {duration}s (max {settings.max_audio_duration_seconds}s)"
            )

        logger.info(f"[{job_id}] Download complete: {final_path} ({duration}s)")
        return final_path, duration

    except subprocess.TimeoutExpired:
        raise RuntimeError("Download timed out after 5 minutes")


async def get_audio_duration(file_path: str) -> int:
    """Get audio duration in seconds using ffprobe."""
    loop = asyncio.get_event_loop()
    cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path,
    ]
    result = await loop.run_in_executor(
        None,
        lambda: subprocess.run(cmd, capture_output=True, text=True),
    )
    try:
        return int(float(result.stdout.strip()))
    except (ValueError, AttributeError):
        return 0


def cleanup_job_files(job_id: str):
    """Remove all temp files for a job. Call after extract_task completes."""
    import glob
    for f in glob.glob(f"/tmp/clipos/{job_id}*"):
        try:
            os.remove(f)
            logger.info(f"[{job_id}] Cleaned up: {f}")
        except OSError:
            pass
