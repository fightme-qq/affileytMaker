import shutil
import subprocess
from pathlib import Path

from .dependencies import ffmpeg_path


def _download_with_python(url: str, output_path: Path, height: int) -> bool:
    try:
        import yt_dlp  # type: ignore
    except ImportError:
        return False

    ffmpeg = ffmpeg_path()
    opts = {
        "format": (
            f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
            f"best[height<={height}][ext=mp4]/best"
        ),
        "outtmpl": str(output_path.with_suffix(".%(ext)s")),
        "merge_output_format": "mp4",
        "quiet": False,
        "no_warnings": False,
    }
    if ffmpeg:
        opts["ffmpeg_location"] = ffmpeg
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=True)
        prepared = Path(ydl.prepare_filename(info))
        candidates = [prepared, prepared.with_suffix(".mp4"), output_path]
        for candidate in candidates:
            if candidate.exists():
                if candidate != output_path:
                    candidate.replace(output_path)
                return True
    return output_path.exists()


def _download_with_cli(url: str, output_path: Path, height: int) -> bool:
    if not shutil.which("yt-dlp"):
        return False

    fmt = (
        f"bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/"
        f"best[height<={height}][ext=mp4]/best"
    )
    cmd = [
        "yt-dlp",
        "--format",
        fmt,
        "--merge-output-format",
        "mp4",
        "--output",
        str(output_path.with_suffix(".%(ext)s")),
        url,
    ]
    subprocess.run(cmd, check=True)
    if output_path.exists():
        return True
    for candidate in output_path.parent.glob(output_path.stem + ".*"):
        if candidate.suffix.lower() in {".mp4", ".mkv", ".webm"}:
            candidate.replace(output_path)
            return True
    return False


def download_source(url: str, output_path: Path, height: int = 720) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)

    if _download_with_python(url, output_path, height):
        return output_path
    if _download_with_cli(url, output_path, height):
        return output_path

    raise RuntimeError(
        "yt-dlp is not installed. Run `python -m pip install -r requirements.txt` "
        "or install the yt-dlp CLI."
    )
