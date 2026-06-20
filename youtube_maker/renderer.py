import json
import subprocess
from pathlib import Path
from typing import Any

from .config import render_top_cta_seconds, render_top_cta_text
from .dependencies import ffmpeg_path, require_ffmpeg
from .transcriber import _caption_language, _escape_ass_text, _format_ass_timestamp, caption_events_for_segments


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
ScaledBorderAndShadow: yes
WrapStyle: 0

[V4+ Styles]
Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding
Style: ViralCaption,Arial,84,&H0000E6FF,&H00FFFFFF,&H00141414,&H96000000,-1,0,0,0,100,100,0,0,1,8,1,2,96,96,300,1
Style: HookTitle,Arial,66,&H0000E6FF,&H00FFFFFF,&H00141414,&H96000000,-1,0,0,0,100,100,0,0,1,8,1,8,80,80,145,1
Style: Takeaway,Arial,72,&H0000E6FF,&H00FFFFFF,&H00141414,&H96000000,-1,0,0,0,100,100,0,0,1,8,1,8,90,90,235,1

[Events]
Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text
"""


def _clip_segments(transcript: dict[str, Any], start: float, end: float) -> list[dict[str, Any]]:
    clipped = []
    for segment in transcript.get("segments", []):
        seg_start = float(segment["start"])
        seg_end = float(segment["end"])
        if seg_end <= start or seg_start >= end:
            continue
        clipped_segment = {
            "start": max(0.0, seg_start - start),
            "end": max(0.05, min(end, seg_end) - start),
            "text": str(segment.get("text", "")).strip(),
        }
        clipped_words = []
        for word in segment.get("words") or []:
            word_start = float(word.get("start", seg_start))
            word_end = float(word.get("end", seg_end))
            if word_end <= start or word_start >= end:
                continue
            clipped_words.append(
                {
                    "word": str(word.get("word", "")).strip(),
                    "start": max(0.0, word_start - start),
                    "end": max(0.01, min(end, word_end) - start),
                }
            )
        if clipped_words:
            clipped_segment["words"] = clipped_words
        clipped.append(clipped_segment)
    return clipped


def write_clip_ass(
    transcript: dict[str, Any],
    highlight: dict[str, Any],
    ass_path: Path,
) -> Path:
    start = float(highlight["start_time"])
    end = float(highlight["end_time"])
    duration = max(0.1, end - start)
    events = []

    top_cta = _escape_ass_text(render_top_cta_text().upper())
    title_end = min(duration, render_top_cta_seconds())
    if top_cta and title_end > 0:
        events.append(
            f"Dialogue: 1,{_format_ass_timestamp(0)},"
            f"{_format_ass_timestamp(title_end)},HookTitle,,0,0,0,,"
            rf"{{\fad(120,180)}}{top_cta}"
        )

    takeaway = _escape_ass_text(str(highlight.get("takeaway") or "").upper())
    if takeaway:
        takeaway_start = max(0.0, duration - 3.6)
        events.append(
            f"Dialogue: 1,{_format_ass_timestamp(takeaway_start)},"
            f"{_format_ass_timestamp(duration)},Takeaway,,0,0,0,,"
            rf"{{\fad(180,180)}}{takeaway}"
        )

    language = _caption_language(transcript)
    for segment in caption_events_for_segments(_clip_segments(transcript, start, end), language=language):
        text = str(segment.get("text", ""))
        if text:
            events.append(
                "Dialogue: 0,"
                f"{_format_ass_timestamp(float(segment['start']))},"
                f"{_format_ass_timestamp(float(segment['end']))},"
                f"ViralCaption,,0,0,0,,{text}"
            )

    ass_path.write_text(ASS_HEADER + "\n".join(events) + "\n", encoding="utf-8")
    return ass_path


def render_clips(
    source_path: Path,
    transcript_path: Path,
    highlights_path: Path,
    clips_dir: Path,
) -> list[dict[str, Any]]:
    require_ffmpeg()
    ffmpeg = ffmpeg_path()
    if not ffmpeg:
        raise RuntimeError("ffmpeg is not available")
    if not source_path.exists():
        raise RuntimeError(f"source video does not exist: {source_path}")

    transcript = json.loads(transcript_path.read_text(encoding="utf-8"))
    highlights_result = json.loads(highlights_path.read_text(encoding="utf-8"))
    highlights = highlights_result.get("highlights", [])
    clips_dir.mkdir(parents=True, exist_ok=True)

    results = []
    for index, highlight in enumerate(highlights, start=1):
        ass_path = clips_dir / f"clip_{index:02d}.ass"
        out_path = clips_dir / f"clip_{index:02d}.mp4"
        write_clip_ass(transcript, highlight, ass_path)

        start = float(highlight["start_time"])
        end = float(highlight["end_time"])
        duration = max(0.1, end - start)
        ass_filter_path = f"clips/{ass_path.name}"
        video_filter = (
            "scale=1080:1920:force_original_aspect_ratio=increase,"
            "crop=1080:1920,"
            f"ass={ass_filter_path}"
        )
        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-ss",
            f"{start:.3f}",
            "-i",
            str(source_path),
            "-t",
            f"{duration:.3f}",
            "-vf",
            video_filter,
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-movflags",
            "+faststart",
            str(out_path),
        ]
        subprocess.run(cmd, check=True, cwd=str(source_path.parent))
        results.append({**highlight, "clip_path": str(out_path), "subtitle_path": str(ass_path)})

    render_result_path = clips_dir / "render_result.json"
    render_result_path.write_text(json.dumps({"clips": results}, ensure_ascii=False, indent=2), encoding="utf-8")
    return results
