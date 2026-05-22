import asyncio
import subprocess
import os
import logging
from pathlib import Path
from backend.models.schemas import ScoredClip

logger = logging.getLogger(__name__)
TMP_DIR = Path("/tmp/clipos")


async def extract_clip(
    job_id: str,
    clip_index: int,
    source_path: str,
    clip: ScoredClip,
    caption_style: str,
    transcript_words: list,
) -> str:
    """
    Cut source file to clip timestamps, reframe to 9:16, burn captions.
    Returns path to the output .mp4 file.
    """
    clip_id = f"{job_id}_clip{clip_index:02d}"
    output_path = str(TMP_DIR / f"{clip_id}.mp4")

    # Check if source has video stream
    has_video = await _has_video_stream(source_path)

    if has_video:
        await _extract_video_clip(source_path, clip, output_path)
    else:
        await _extract_audio_as_video(source_path, clip, output_path)

    # Burn captions
    await burn_captions(
        output_path,
        clip,
        transcript_words,
        caption_style,
        clip_id,
    )

    logger.info(f"[{job_id}] Extracted clip {clip_index}: {output_path}")
    return output_path


async def _has_video_stream(file_path: str) -> bool:
    """Check if file has a video stream."""
    loop = asyncio.get_event_loop()
    cmd = [
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=codec_type",
        "-of", "default=noprint_wrappers=1:nokey=1",
        file_path,
    ]
    result = await loop.run_in_executor(
        None,
        lambda: subprocess.run(cmd, capture_output=True, text=True),
    )
    return "video" in result.stdout


async def _extract_video_clip(source: str, clip: ScoredClip, output: str):
    """Cut video clip and reframe to 9:16 using crop + scale."""
    loop = asyncio.get_event_loop()
    duration = clip.end_s - clip.start_s

    # 9:16 reframe: crop to portrait then scale to 1080x1920
    vf = "crop=ih*9/16:ih,scale=1080:1920,setsar=1"

    cmd = [
        "ffmpeg", "-y",
        "-ss", str(clip.start_s),
        "-i", source,
        "-t", str(duration),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        output,
    ]

    await loop.run_in_executor(
        None,
        lambda: subprocess.run(cmd, capture_output=True, check=True),
    )


async def _extract_audio_as_video(source: str, clip: ScoredClip, output: str):
    """
    For audio-only sources: generate a waveform visualizer as background.
    Creates a dark background with animated waveform + clip audio.
    """
    loop = asyncio.get_event_loop()
    duration = clip.end_s - clip.start_s

    cmd = [
        "ffmpeg", "-y",
        "-ss", str(clip.start_s),
        "-i", source,
        "-t", str(duration),
        "-filter_complex",
        "[0:a]showwaves=s=1080x400:mode=cline:colors=FF4D1C[wave];"
        "color=s=1080x1920:color=#0A0A0A[bg];"
        "[bg][wave]overlay=0:760[v]",
        "-map", "[v]",
        "-map", "0:a",
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "aac", "-b:a", "128k",
        "-r", "30",
        "-movflags", "+faststart",
        output,
    ]

    await loop.run_in_executor(
        None,
        lambda: subprocess.run(cmd, capture_output=True, check=True),
    )


async def burn_captions(
    video_path: str,
    clip: ScoredClip,
    transcript_words: list,
    caption_style: str,
    clip_id: str,
):
    """
    Burn word-highlight captions onto video using ffmpeg drawtext.
    Modifies video_path in place (writes to temp then replaces).
    """
    loop = asyncio.get_event_loop()
    tmp_output = video_path.replace(".mp4", "_captioned.mp4")

    # Get words that fall within this clip's time range
    clip_words = [
        w for w in transcript_words
        if (w["start"] / 1000) >= clip.start_s and (w["end"] / 1000) <= clip.end_s
    ]

    if not clip_words:
        return  # No captions to burn

    # Build drawtext filters based on style
    filters = _build_caption_filters(clip_words, clip.start_s, caption_style)

    if not filters:
        return

    filter_str = ",".join(filters)

    cmd = [
        "ffmpeg", "-y",
        "-i", video_path,
        "-vf", filter_str,
        "-c:v", "libx264", "-preset", "fast", "-crf", "23",
        "-c:a", "copy",
        tmp_output,
    ]

    result = await loop.run_in_executor(
        None,
        lambda: subprocess.run(cmd, capture_output=True, text=True),
    )

    if result.returncode == 0 and os.path.exists(tmp_output):
        os.replace(tmp_output, video_path)
    else:
        logger.warning(f"[{clip_id}] Caption burn failed: {result.stderr[:200]}")


def _build_caption_filters(words: list, clip_start_s: float, style: str) -> list[str]:
    """
    Build ffmpeg drawtext filter strings for each word.
    Each word appears at its timestamp, offset relative to clip start.
    """
    filters = []

    for word in words:
        start = (word["start"] / 1000) - clip_start_s
        end = (word["end"] / 1000) - clip_start_s
        text = word["text"].replace("'", "'\\''").replace(":", "\\:")

        if style == "bold":
            filters.append(
                f"drawtext=text='{text}'"
                f":fontsize=80:fontcolor=white:fontfile=/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
                f":x=(w-text_w)/2:y=(h-text_h)/2"
                f":enable='between(t,{start:.3f},{end:.3f})'"
                f":box=1:boxcolor=black@0.5:boxborderw=10"
            )
        elif style == "pill":
            filters.append(
                f"drawtext=text='{text}'"
                f":fontsize=48:fontcolor=white"
                f":x=(w-text_w)/2:y=h-200"
                f":enable='between(t,{start:.3f},{end:.3f})'"
                f":box=1:boxcolor=black@0.7:boxborderw=20"
            )
        elif style == "minimal":
            filters.append(
                f"drawtext=text='{text}'"
                f":fontsize=36:fontcolor=white@0.9"
                f":x=50:y=50"
                f":enable='between(t,{start:.3f},{end:.3f})'"
            )
        else:  # pop — same position as bold but we'd add animation in prod
            filters.append(
                f"drawtext=text='{text}'"
                f":fontsize=72:fontcolor=#FF4D1C"
                f":x=(w-text_w)/2:y=(h-text_h)/2"
                f":enable='between(t,{start:.3f},{end:.3f})'"
                f":box=1:boxcolor=black@0.6:boxborderw=15"
            )

    return filters
