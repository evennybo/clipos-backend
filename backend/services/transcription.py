import asyncio
import logging
import httpx
from tenacity import retry, stop_after_attempt, wait_exponential
from backend.core.config import get_settings

logger = logging.getLogger(__name__)
ASSEMBLYAI_BASE = "https://api.assemblyai.com/v2"


async def transcribe_audio(job_id: str, file_path: str) -> dict:
    """
    Upload audio to AssemblyAI and return full transcript with word timestamps.
    Uses exponential backoff polling to avoid rate limits.
    """
    settings = get_settings()
    headers = {"authorization": settings.assemblyai_api_key}

    async with httpx.AsyncClient(timeout=60) as client:
        # 1. Upload file
        logger.info(f"[{job_id}] Uploading to AssemblyAI")
        with open(file_path, "rb") as f:
            upload_resp = await client.post(
                f"{ASSEMBLYAI_BASE}/upload",
                headers=headers,
                content=f.read(),
            )
        upload_resp.raise_for_status()
        audio_url = upload_resp.json()["upload_url"]

        # 2. Submit transcription job
        transcript_resp = await client.post(
            f"{ASSEMBLYAI_BASE}/transcript",
            headers=headers,
            json={
                "audio_url": audio_url,
                "speaker_labels": True,
                "word_boost": [],
                "punctuate": True,
                "format_text": True,
            },
        )
        transcript_resp.raise_for_status()
        transcript_id = transcript_resp.json()["id"]
        logger.info(f"[{job_id}] AssemblyAI transcript ID: {transcript_id}")

        # 3. Poll with exponential backoff
        result = await _poll_transcript(job_id, transcript_id, headers)
        return result


@retry(
    stop=stop_after_attempt(40),
    wait=wait_exponential(multiplier=2, min=4, max=30),
)
async def _poll_transcript(job_id: str, transcript_id: str, headers: dict) -> dict:
    """Poll AssemblyAI until transcript is complete."""
    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.get(
            f"{ASSEMBLYAI_BASE}/transcript/{transcript_id}",
            headers=headers,
        )
        resp.raise_for_status()
        data = resp.json()
        status = data["status"]

        if status == "completed":
            logger.info(f"[{job_id}] Transcription complete, {len(data.get('words', []))} words")
            return {
                "text": data["text"],
                "words": data.get("words", []),
                "utterances": data.get("utterances", []),
                "duration": data.get("audio_duration"),
            }
        elif status == "error":
            raise RuntimeError(f"AssemblyAI error: {data.get('error')}")
        else:
            logger.debug(f"[{job_id}] Transcript status: {status}, waiting...")
            raise Exception(f"Not ready yet: {status}")  # triggers retry


def build_transcript_for_scoring(transcript: dict) -> str:
    """
    Build a formatted transcript string with timestamps for Claude scoring.
    Format: [MM:SS] Speaker: text
    """
    lines = []
    utterances = transcript.get("utterances", [])

    if utterances:
        for utt in utterances:
            start_s = utt["start"] / 1000
            mm = int(start_s // 60)
            ss = int(start_s % 60)
            speaker = "Host" if utt.get("speaker") == "A" else "Guest"
            lines.append(f"[{mm:02d}:{ss:02d}] {speaker}: {utt['text']}")
    else:
        # Fallback: chunk words into ~30s blocks
        words = transcript.get("words", [])
        chunk, chunk_start = [], None
        for word in words:
            if chunk_start is None:
                chunk_start = word["start"] / 1000
            chunk.append(word["text"])
            if (word["end"] / 1000 - chunk_start) >= 30:
                mm = int(chunk_start // 60)
                ss = int(chunk_start % 60)
                lines.append(f"[{mm:02d}:{ss:02d}] {' '.join(chunk)}")
                chunk, chunk_start = [], None
        if chunk:
            lines.append(f"[{mm:02d}:{ss:02d}] {' '.join(chunk)}")

    return "\n".join(lines)
