import json
import math
import re
from pathlib import Path
from typing import Any


VIRAL_KEYWORDS = {
    "en": [
        "secret", "mistake", "wrong", "never", "nobody", "always", "best",
        "worst", "why", "how", "really", "truth", "problem", "important",
        "crazy", "insane", "surprising", "change", "money", "win", "lose",
    ],
    "ru": [
        "секрет", "ошибка", "никто", "никогда", "всегда", "лучший",
        "худший", "почему", "как", "правда", "проблема", "важно",
        "деньги", "изменит", "реально", "главное", "смотри",
    ],
}


def _words(text: str) -> list[str]:
    return re.findall(r"[\w']+", text.lower(), flags=re.UNICODE)


def _language(transcript: dict[str, Any]) -> str:
    lang = str(transcript.get("language") or "").lower()
    return "ru" if lang.startswith("ru") else "en"


def _keyword_score(text: str, lang: str) -> float:
    words = set(_words(text))
    keywords = VIRAL_KEYWORDS.get(lang, VIRAL_KEYWORDS["en"])
    return min(25.0, sum(4.0 for keyword in keywords if keyword in words))


def _duration_score(duration: float) -> float:
    if duration < 8:
        return max(0.0, duration)
    if 20 <= duration <= 60:
        return 25.0
    if 12 <= duration < 20:
        return 18.0
    if 60 < duration <= 90:
        return 16.0
    return 8.0


def _density_score(text: str, duration: float) -> float:
    if duration <= 0:
        return 0.0
    wps = len(_words(text)) / duration
    return min(25.0, wps * 12.0)


def _emotion_score(text: str) -> float:
    score = 0.0
    score += text.count("!") * 4.0
    score += text.count("?") * 3.0
    repeated = re.findall(r"\b(\w+)\b(?:[,\s]+\1\b)+", text.lower())
    score += min(8.0, len(repeated) * 4.0)
    return min(15.0, score)


def _title_from_text(text: str, lang: str) -> str:
    words = _words(text)
    if not words:
        return "BEST MOMENT" if lang == "en" else "ЛУЧШИЙ МОМЕНТ"
    if lang == "ru":
        if "почему" in words:
            return "ВОТ ПОЧЕМУ"
        if "ошибка" in words:
            return "ГЛАВНАЯ ОШИБКА"
        if "секрет" in words:
            return "СЕКРЕТ ВОТ В ЧЕМ"
        return "СИЛЬНЫЙ МОМЕНТ"
    if "why" in words:
        return "HERE'S WHY"
    if "mistake" in words or "wrong" in words:
        return "THE BIG MISTAKE"
    if "secret" in words:
        return "THE SECRET"
    if "really" in words:
        return "LISTEN TO THIS"
    return "BEST MOMENT"


def _build_candidates(segments: list[dict[str, Any]], min_seconds: float, max_seconds: float) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for start_index, first in enumerate(segments):
        start = float(first["start"])
        text_parts: list[str] = []
        end = start
        for segment in segments[start_index:]:
            end = float(segment["end"])
            text_parts.append(str(segment.get("text", "")).strip())
            duration = end - start
            if duration >= min_seconds or segment is segments[-1]:
                candidates.append(
                    {
                        "start_time": max(0.0, start - 0.15),
                        "end_time": end + 0.25,
                        "text": " ".join(part for part in text_parts if part),
                    }
                )
            if duration >= max_seconds:
                break
    return candidates


def _overlap(a: dict[str, Any], b: dict[str, Any]) -> float:
    start = max(float(a["start_time"]), float(b["start_time"]))
    end = min(float(a["end_time"]), float(b["end_time"]))
    if end <= start:
        return 0.0
    shorter = min(
        float(a["end_time"]) - float(a["start_time"]),
        float(b["end_time"]) - float(b["start_time"]),
    )
    return (end - start) / max(0.001, shorter)


def detect_highlights(
    transcript: dict[str, Any],
    num_clips: int = 3,
    min_seconds: float = 20,
    max_seconds: float = 60,
) -> dict[str, Any]:
    segments = [s for s in transcript.get("segments", []) if str(s.get("text", "")).strip()]
    if not segments:
        raise RuntimeError("transcript has no text segments")

    duration = float(transcript.get("duration") or segments[-1]["end"])
    if duration < min_seconds:
        min_seconds = max(3.0, math.floor(duration * 0.6))
        max_seconds = max(min_seconds, duration)

    lang = _language(transcript)
    scored = []
    for candidate in _build_candidates(segments, min_seconds, max_seconds):
        start = float(candidate["start_time"])
        end = min(duration, float(candidate["end_time"]))
        clip_duration = end - start
        text = str(candidate["text"])
        score = (
            _duration_score(clip_duration)
            + _density_score(text, clip_duration)
            + _keyword_score(text, lang)
            + _emotion_score(text)
        )
        scored.append(
            {
                "title": _title_from_text(text, lang),
                "start_time": round(start, 3),
                "end_time": round(end, 3),
                "duration": round(clip_duration, 3),
                "score": int(round(min(100.0, score))),
                "hook_sentence": text[:180],
                "virality_reason": "Local heuristic: density, hook keywords, emotion markers, and short-form duration fit.",
                "text": text,
            }
        )

    selected: list[dict[str, Any]] = []
    for candidate in sorted(scored, key=lambda item: item["score"], reverse=True):
        if all(_overlap(candidate, existing) < 0.45 for existing in selected):
            selected.append(candidate)
        if len(selected) >= num_clips:
            break

    return {
        "strategy": "local_heuristic_v1",
        "language": lang,
        "num_candidates": len(scored),
        "highlights": selected,
    }


def detect_highlights_file(
    transcript_path: Path,
    highlights_path: Path,
    num_clips: int = 3,
    min_seconds: float = 20,
    max_seconds: float = 60,
) -> dict[str, Any]:
    transcript = json.loads(transcript_path.read_text(encoding="utf-8"))
    result = detect_highlights(
        transcript,
        num_clips=num_clips,
        min_seconds=min_seconds,
        max_seconds=max_seconds,
    )
    highlights_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result

