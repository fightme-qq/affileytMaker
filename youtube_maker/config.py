import os
from pathlib import Path


DEFAULT_VIDEOS_ROOT = Path(r"E:\videos")
DEFAULT_WHISPER_MODEL = "base"
DEFAULT_WHISPER_DEVICE = "auto"
DEFAULT_RENDER_TOP_CTA_TEXT = "СДЕЛАЙ ТАКИЕ ЖЕ ШОРТСЫ\nССЫЛКА В ОПИСАНИИ"
DEFAULT_RENDER_TOP_CTA_SECONDS = 3.2


def load_env_file() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:
        return
    load_dotenv()


def videos_root() -> Path:
    load_env_file()
    raw = os.getenv("VIDEOS_ROOT", str(DEFAULT_VIDEOS_ROOT)).strip()
    return Path(raw).expanduser()


def huggingface_cache_root() -> Path:
    root = videos_root() / "cache" / "huggingface"
    return Path(os.getenv("HF_HOME", str(root))).expanduser()


def configure_model_cache() -> Path:
    cache_root = huggingface_cache_root()
    hub_cache = Path(os.getenv("HUGGINGFACE_HUB_CACHE", str(cache_root / "hub"))).expanduser()
    transformers_cache = Path(os.getenv("TRANSFORMERS_CACHE", str(cache_root / "transformers"))).expanduser()
    for path in (cache_root, hub_cache, transformers_cache):
        path.mkdir(parents=True, exist_ok=True)

    os.environ.setdefault("HF_HOME", str(cache_root))
    os.environ.setdefault("HUGGINGFACE_HUB_CACHE", str(hub_cache))
    os.environ.setdefault("TRANSFORMERS_CACHE", str(transformers_cache))
    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
    return cache_root


def whisper_model() -> str:
    load_env_file()
    return os.getenv("LOCAL_WHISPER_MODEL", DEFAULT_WHISPER_MODEL).strip() or DEFAULT_WHISPER_MODEL


def whisper_device() -> str:
    load_env_file()
    return os.getenv("LOCAL_WHISPER_DEVICE", DEFAULT_WHISPER_DEVICE).strip().lower() or DEFAULT_WHISPER_DEVICE


def render_top_cta_text() -> str:
    load_env_file()
    raw = os.getenv("RENDER_TOP_CTA_TEXT", DEFAULT_RENDER_TOP_CTA_TEXT).strip()
    return raw.replace("\\n", "\n")


def render_top_cta_seconds() -> float:
    load_env_file()
    raw = os.getenv("RENDER_TOP_CTA_SECONDS", str(DEFAULT_RENDER_TOP_CTA_SECONDS)).strip()
    try:
        return max(0.0, float(raw))
    except ValueError:
        return DEFAULT_RENDER_TOP_CTA_SECONDS
