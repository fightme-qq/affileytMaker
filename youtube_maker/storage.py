import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from .config import videos_root


@dataclass
class JobPaths:
    job_id: str
    root: Path
    source: Path
    audio: Path
    transcript: Path
    subtitles: Path
    styled_subtitles: Path
    highlights: Path
    clips_dir: Path
    manifest: Path


@dataclass
class JobManifest:
    job_id: str
    source_url: str
    status: str
    created_at: str
    updated_at: str
    paths: dict[str, str] = field(default_factory=dict)
    error: str | None = None


def ensure_storage(root: Path | None = None) -> Path:
    base = root or videos_root()
    for child in (
        "downloads",
        "jobs",
        "cache",
        "cache/whisper",
        "cache/huggingface",
        "cache/huggingface/hub",
        "cache/huggingface/transformers",
        "logs",
    ):
        (base / child).mkdir(parents=True, exist_ok=True)
    return base


def extract_youtube_id(url: str) -> str | None:
    parsed = urlparse(url)
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]

    if host == "youtu.be":
        value = parsed.path.strip("/").split("/", 1)[0]
        return value or None

    if "youtube.com" in host:
        if parsed.path == "/watch":
            return parse_qs(parsed.query).get("v", [""])[0] or None
        match = re.search(r"/(?:shorts|embed|live)/([^/?#&]+)", parsed.path)
        if match:
            return match.group(1)

    return None


def safe_job_id(url: str) -> str:
    video_id = extract_youtube_id(url)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    if video_id:
        return f"{stamp}_{video_id}"
    return f"{stamp}_manual"


def create_job(url: str, root: Path | None = None) -> tuple[JobPaths, JobManifest]:
    base = ensure_storage(root)
    job_id = safe_job_id(url)
    job_root = base / "jobs" / job_id
    clips_dir = job_root / "clips"
    clips_dir.mkdir(parents=True, exist_ok=True)

    paths = JobPaths(
        job_id=job_id,
        root=job_root,
        source=job_root / "source.mp4",
        audio=job_root / "audio.wav",
        transcript=job_root / "transcript.json",
        subtitles=job_root / "subtitles.srt",
        styled_subtitles=job_root / "subtitles.ass",
        highlights=job_root / "highlights.json",
        clips_dir=clips_dir,
        manifest=job_root / "job.json",
    )
    now = datetime.now(timezone.utc).isoformat()
    manifest = JobManifest(
        job_id=job_id,
        source_url=url,
        status="created",
        created_at=now,
        updated_at=now,
        paths={
            "root": str(paths.root),
            "source": str(paths.source),
            "audio": str(paths.audio),
            "transcript": str(paths.transcript),
            "subtitles": str(paths.subtitles),
            "styled_subtitles": str(paths.styled_subtitles),
            "highlights": str(paths.highlights),
            "clips_dir": str(paths.clips_dir),
        },
    )
    write_manifest(paths, manifest)
    return paths, manifest


def write_manifest(paths: JobPaths, manifest: JobManifest) -> None:
    manifest.updated_at = datetime.now(timezone.utc).isoformat()
    payload: dict[str, Any] = asdict(manifest)
    paths.manifest.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
