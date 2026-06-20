import importlib.util
import shutil
import subprocess
from dataclasses import dataclass


@dataclass
class DependencyStatus:
    name: str
    ok: bool
    detail: str


def _python_package(name: str, import_name: str | None = None) -> DependencyStatus:
    module_name = import_name or name
    spec = importlib.util.find_spec(module_name)
    if spec is None:
        return DependencyStatus(name=name, ok=False, detail="not installed")
    return DependencyStatus(name=name, ok=True, detail="python package available")


def _binary(name: str, version_args: list[str]) -> DependencyStatus:
    path = shutil.which(name)
    if not path:
        return DependencyStatus(name=name, ok=False, detail="not found in PATH")

    try:
        result = subprocess.run(
            [name, *version_args],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception as exc:
        return DependencyStatus(name=name, ok=False, detail=f"found at {path}, version check failed: {exc}")

    first_line = (result.stdout or result.stderr or "").splitlines()
    version = first_line[0] if first_line else "version unknown"
    return DependencyStatus(name=name, ok=True, detail=version)


def ffmpeg_path() -> str | None:
    path = shutil.which("ffmpeg")
    if path:
        return path

    try:
        import imageio_ffmpeg  # type: ignore
    except ImportError:
        return None

    return imageio_ffmpeg.get_ffmpeg_exe()


def _ffmpeg() -> DependencyStatus:
    path = ffmpeg_path()
    if not path:
        return DependencyStatus(name="ffmpeg", ok=False, detail="not found in PATH and imageio-ffmpeg not installed")

    try:
        result = subprocess.run(
            [path, "-version"],
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except Exception as exc:
        return DependencyStatus(name="ffmpeg", ok=False, detail=f"found at {path}, version check failed: {exc}")

    first_line = (result.stdout or result.stderr or "").splitlines()
    version = first_line[0] if first_line else "version unknown"
    return DependencyStatus(name="ffmpeg", ok=True, detail=version)


def check_dependencies() -> list[DependencyStatus]:
    return [
        _python_package("python-dotenv", "dotenv"),
        _python_package("yt-dlp", "yt_dlp"),
        _python_package("imageio-ffmpeg", "imageio_ffmpeg"),
        _python_package("faster-whisper", "faster_whisper"),
        _binary("yt-dlp", ["--version"]),
        _ffmpeg(),
    ]


def require_ffmpeg() -> None:
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError(
            "ffmpeg is not installed or not in PATH. Install imageio-ffmpeg or system ffmpeg before audio extraction and rendering."
        )
