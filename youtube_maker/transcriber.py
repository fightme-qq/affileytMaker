import json
import re
from pathlib import Path
from typing import Any

from .config import configure_model_cache, whisper_device, whisper_model


KEYWORDS = {
    "en": {
        "secret", "mistake", "wrong", "never", "nobody", "always", "best",
        "worst", "why", "how", "really", "truth", "problem", "important",
        "crazy", "insane", "surprising", "change", "money", "win", "lose",
        "long", "cool",
    },
    "ru": {
        "секрет", "ошибка", "никто", "никогда", "всегда", "лучший",
        "худший", "почему", "как", "правда", "проблема", "важно",
        "деньги", "изменит", "реально", "главное", "смотри",
    },
}

DANGLING_WORDS = {
    "en": {
        "a", "an", "the", "and", "or", "but", "of", "to", "in", "on",
        "at", "for", "with", "from", "by", "as", "if", "that", "this",
        "these", "those", "is", "are", "was", "were", "will", "would",
        "can", "could", "should", "has", "have", "had",
    },
    "ru": {
        "и", "или", "но", "а", "в", "во", "на", "по", "к", "ко", "с",
        "со", "у", "о", "об", "от", "до", "для", "из", "за", "что",
        "как", "это", "этот", "эта", "эти",
    },
}


def _format_srt_timestamp(seconds: float) -> str:
    total_ms = max(0, int(round(seconds * 1000)))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _format_ass_timestamp(seconds: float) -> str:
    total_cs = max(0, int(round(seconds * 100)))
    cs = total_cs % 100
    total_s = total_cs // 100
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _escape_ass_text(text: str) -> str:
    return (
        text.strip()
        .replace("\\", "\\\\")
        .replace("{", "\\{")
        .replace("}", "\\}")
        .replace("\r", "")
        .replace("\n", "\\N")
    )


def _plain_word(value: str) -> str:
    return re.sub(r"[^\w']", "", value.lower(), flags=re.UNICODE)


def _caption_language(transcript: dict[str, Any]) -> str:
    lang = str(transcript.get("language") or "").lower()
    return "ru" if lang.startswith("ru") else "en"


def _highlight_word(word: str, language: str) -> str:
    escaped = _escape_ass_text(word)
    if _plain_word(word) in KEYWORDS.get(language, KEYWORDS["en"]):
        return r"{\c&H0000E6FF&\bord10}" + escaped + r"{\c&H00FFFFFF&\bord8}"
    return escaped


def _wrap_caption_words(words: list[str], language: str, max_line_chars: int = 22) -> str:
    if not words:
        return ""

    lines: list[list[str]] = [[]]
    current_len = 0
    for word in words:
        clean_len = len(word)
        if lines[-1] and current_len + clean_len + 1 > max_line_chars and len(lines) < 2:
            lines.append([])
            current_len = 0
        lines[-1].append(word)
        current_len += clean_len + (1 if current_len else 0)

    return r"\N".join(
        " ".join(_highlight_word(word, language) for word in line)
        for line in lines
        if line
    )


def _segment_words(segment: dict[str, Any]) -> list[dict[str, Any]]:
    timed_words = []
    for item in segment.get("words") or []:
        text = str(item.get("word", "")).strip()
        if not text:
            continue
        timed_words.append(
            {
                "word": text,
                "start": float(item.get("start", segment["start"])),
                "end": float(item.get("end", segment["end"])),
            }
        )
    if timed_words:
        return timed_words

    # Backward-compatible approximation for transcripts created before
    # word-level Whisper timestamps were enabled.
    words = re.findall(r"\S+", str(segment.get("text", "")).strip())
    if not words:
        return []
    start = float(segment["start"])
    end = float(segment["end"])
    duration = max(0.1, end - start)
    return [
        {
            "word": word,
            "start": start + duration * (index / len(words)),
            "end": start + duration * ((index + 1) / len(words)),
        }
        for index, word in enumerate(words)
    ]


def _best_line_break(words: list[dict[str, Any]], language: str, max_line_chars: int) -> int | None:
    if sum(len(str(item["word"])) for item in words) + len(words) - 1 <= max_line_chars:
        return None

    dangling = DANGLING_WORDS.get(language, DANGLING_WORDS["en"])
    best: tuple[int, int] | None = None
    for index in range(1, len(words)):
        left = " ".join(str(item["word"]) for item in words[:index])
        right = " ".join(str(item["word"]) for item in words[index:])
        penalty = abs(len(left) - len(right))
        if len(left) > max_line_chars or len(right) > max_line_chars:
            penalty += 100
        if _plain_word(str(words[index - 1]["word"])) in dangling:
            penalty += 1000
        candidate = (penalty, index)
        if best is None or candidate < best:
            best = candidate
    return best[1] if best else None


def _wrap_karaoke_words(
    words: list[dict[str, Any]],
    language: str,
    max_line_chars: int = 24,
) -> str:
    if not words:
        return ""

    rendered: list[str] = []
    line_break = _best_line_break(words, language, max_line_chars)
    for index, item in enumerate(words):
        word = str(item["word"])
        if index + 1 < len(words):
            next_start = float(words[index + 1]["start"])
            duration = max(0.01, next_start - float(item["start"]))
        else:
            duration = max(0.01, float(item["end"]) - float(item["start"]))
        duration_cs = max(1, int(round(duration * 100)))

        separator = "" if index == 0 else (r"\N" if index == line_break else " ")

        rendered.append(f"{separator}{{\\kf{duration_cs}}}{_escape_ass_text(word)}")
    return "".join(rendered)


def _semantic_word_chunks(
    words: list[dict[str, Any]],
    language: str,
    max_words: int,
    max_chars: int,
) -> list[list[dict[str, Any]]]:
    chunks: list[list[dict[str, Any]]] = []
    dangling = DANGLING_WORDS.get(language, DANGLING_WORDS["en"])
    start = 0
    while start < len(words):
        end = start
        chars = 0
        while end < len(words) and end - start < max_words:
            word_length = len(str(words[end]["word"]))
            next_chars = chars + word_length + (1 if chars else 0)
            if end > start and next_chars > max_chars:
                break
            chars = next_chars
            end += 1
            current_word = str(words[end - 1]["word"])
            if re.search(r"[.!?;:]$", current_word):
                break
            if end - start >= 2 and current_word.endswith(","):
                break

        if end < len(words) and end - start > 3:
            while end - start > 3 and _plain_word(str(words[end - 1]["word"])) in dangling:
                end -= 1

        if end <= start:
            end = start + 1
        chunks.append(words[start:end])
        start = end
    return chunks


def caption_events_for_segments(
    segments: list[dict[str, Any]],
    language: str = "en",
    max_words: int = 9,
    max_line_chars: int = 25,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    runs: list[list[dict[str, Any]]] = []
    for segment in segments:
        for word in _segment_words(segment):
            if not runs or (runs[-1] and float(word["start"]) - float(runs[-1][-1]["end"]) > 1.0):
                runs.append([])
            runs[-1].append(word)

    for run in runs:
        for chunk in _semantic_word_chunks(
            run,
            language=language,
            max_words=max_words,
            max_chars=max_line_chars * 2,
        ):
            chunk_start = float(chunk[0]["start"])
            chunk_end = float(chunk[-1]["end"])
            if chunk_end - chunk_start < 0.55:
                chunk_end = chunk_start + 0.55
            events.append(
                {
                    "start": chunk_start,
                    "end": chunk_end,
                    "text": _wrap_karaoke_words(
                        chunk,
                        language=language,
                        max_line_chars=max_line_chars,
                    ),
                }
            )
    return events


def _resolve_device() -> str:
    device = whisper_device()
    if device != "auto":
        return device

    try:
        import torch  # type: ignore
    except ImportError:
        return "cpu"
    return "cuda" if torch.cuda.is_available() else "cpu"


def write_srt(transcript: dict[str, Any], subtitles_path: Path) -> Path:
    lines: list[str] = []
    for index, segment in enumerate(transcript.get("segments", []), start=1):
        start = _format_srt_timestamp(float(segment["start"]))
        end = _format_srt_timestamp(float(segment["end"]))
        text = str(segment.get("text", "")).strip().replace("\r", "").replace("\n", " ")
        lines.extend([str(index), f"{start} --> {end}", text, ""])

    subtitles_path.write_text("\n".join(lines), encoding="utf-8")
    return subtitles_path


def write_ass(transcript: dict[str, Any], subtitles_path: Path) -> Path:
    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: ViralCaption,Arial,84,&H0000E6FF,&H00FFFFFF,&H00141414,&H96000000,-1,0,0,0,100,100,0,0,1,8,1,2,96,96,300,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""
    events = []
    language = _caption_language(transcript)
    for segment in caption_events_for_segments(transcript.get("segments", []), language=language):
        start = _format_ass_timestamp(float(segment["start"]))
        end = _format_ass_timestamp(float(segment["end"]))
        text = str(segment.get("text", ""))
        if text:
            events.append(f"Dialogue: 0,{start},{end},ViralCaption,,0,0,0,,{text}")

    subtitles_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return subtitles_path


def transcribe_audio(
    audio_path: Path,
    transcript_path: Path,
    subtitles_path: Path,
    styled_subtitles_path: Path | None = None,
    language: str | None = None,
) -> dict[str, Any]:
    if not audio_path.exists():
        raise RuntimeError(f"audio file does not exist: {audio_path}")

    cache_root = configure_model_cache()
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            "faster-whisper is not installed. Run `python -m pip install -r requirements-local.txt`."
        ) from exc

    model_name = whisper_model()
    device = _resolve_device()
    compute_type = "float16" if device == "cuda" else "int8"
    print(f"Transcribing: model={model_name} device={device} cache={cache_root}", flush=True)

    model = WhisperModel(
        model_name,
        device=device,
        compute_type=compute_type,
        download_root=str(cache_root / "models"),
    )
    segments_iter, info = model.transcribe(
        str(audio_path),
        language=language,
        beam_size=5,
        vad_filter=True,
        condition_on_previous_text=False,
        word_timestamps=True,
    )

    segments = []
    for segment in segments_iter:
        segment_data = {
            "start": float(segment.start),
            "end": float(segment.end),
            "text": (segment.text or "").strip(),
        }
        words = []
        for word in segment.words or []:
            text = str(word.word or "").strip()
            if text:
                words.append(
                    {
                        "start": float(word.start),
                        "end": float(word.end),
                        "word": text,
                        "probability": float(word.probability),
                    }
                )
        segment_data["words"] = words
        segments.append(segment_data)
    duration = float(getattr(info, "duration", 0.0)) or (segments[-1]["end"] if segments else 0.0)
    transcript = {
        "duration": duration,
        "language": getattr(info, "language", None),
        "language_probability": getattr(info, "language_probability", None),
        "model": model_name,
        "device": device,
        "segments": segments,
    }

    transcript_path.write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")
    write_srt(transcript, subtitles_path)
    if styled_subtitles_path is not None:
        write_ass(transcript, styled_subtitles_path)
    return transcript
