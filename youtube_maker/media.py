import subprocess
from pathlib import Path

from .dependencies import ffmpeg_path, require_ffmpeg


def extract_audio(source_path: Path, audio_path: Path) -> Path:
    require_ffmpeg()
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("ffmpeg is not available")
    if not source_path.exists():
        raise RuntimeError(f"source video does not exist: {source_path}")

    audio_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-i",
        str(source_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-c:a",
        "pcm_s16le",
        str(audio_path),
    ]
    subprocess.run(cmd, check=True)
    return audio_path
