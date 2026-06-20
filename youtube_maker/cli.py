import argparse
import json
import sys

from .config import (
    configure_model_cache,
    render_top_cta_seconds,
    render_top_cta_text,
    videos_root,
    whisper_device,
    whisper_model,
)
from .dependencies import check_dependencies
from .downloader import download_source
from .highlights import detect_highlights_file
from .media import extract_audio
from .renderer import render_clips
from .storage import create_job, ensure_storage, write_manifest
from .transcriber import transcribe_audio


def _configure_stdio() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def cmd_init_storage(_args: argparse.Namespace) -> int:
    root = ensure_storage()
    print(f"Storage ready: {root}")
    return 0


def cmd_doctor(_args: argparse.Namespace) -> int:
    statuses = check_dependencies()
    width = max(len(item.name) for item in statuses)
    failed = False
    for item in statuses:
        marker = "OK" if item.ok else "MISSING"
        print(f"{item.name:<{width}}  {marker:<7}  {item.detail}")
        failed = failed or not item.ok
    return 1 if failed else 0


def cmd_process_url(args: argparse.Namespace) -> int:
    paths, manifest = create_job(args.url)
    print(f"Job created: {paths.job_id}")
    print(f"Job dir:     {paths.root}")

    if args.dry_run:
        manifest.status = "dry_run"
        write_manifest(paths, manifest)
        print("Dry run complete. No video was downloaded.")
        return 0

    try:
        manifest.status = "downloading"
        write_manifest(paths, manifest)
        source = download_source(args.url, paths.source, height=args.format)

        manifest.status = "downloaded"
        manifest.paths["source"] = str(source)
        write_manifest(paths, manifest)

        print(f"Downloaded:   {source}")
        if args.download_only:
            print("Download-only mode complete.")
            return 0

        manifest.status = "extracting_audio"
        write_manifest(paths, manifest)
        audio = extract_audio(source, paths.audio)

        manifest.status = "audio_extracted"
        manifest.paths["audio"] = str(audio)
        write_manifest(paths, manifest)

        print(f"Audio:        {audio}")
        if args.audio_only:
            print("Audio-only mode complete.")
            return 0

        manifest.status = "transcribing"
        write_manifest(paths, manifest)
        transcript = transcribe_audio(
            audio,
            paths.transcript,
            paths.subtitles,
            paths.styled_subtitles,
            language=args.language,
        )

        manifest.status = "transcribed"
        manifest.paths["transcript"] = str(paths.transcript)
        manifest.paths["subtitles"] = str(paths.subtitles)
        manifest.paths["styled_subtitles"] = str(paths.styled_subtitles)
        write_manifest(paths, manifest)

        print(f"Transcript:   {paths.transcript}")
        print(f"Subtitles:    {paths.subtitles}")
        print(f"Styled subs:  {paths.styled_subtitles}")
        print(f"Segments:     {len(transcript.get('segments', []))}")
        print(f"Language:     {transcript.get('language')}")
        if args.transcribe_only:
            print("Transcribe-only mode complete.")
            return 0

        manifest.status = "detecting_highlights"
        write_manifest(paths, manifest)
        highlights = detect_highlights_file(
            paths.transcript,
            paths.highlights,
            num_clips=args.num_clips,
            min_seconds=args.min_clip_seconds,
            max_seconds=args.max_clip_seconds,
        )

        manifest.status = "highlights_detected"
        manifest.paths["highlights"] = str(paths.highlights)
        write_manifest(paths, manifest)

        print(f"Highlights:   {paths.highlights}")
        print(f"Selected:     {len(highlights.get('highlights', []))}")
        if args.no_render:
            print("Render skipped.")
            return 0

        manifest.status = "rendering"
        write_manifest(paths, manifest)
        clips = render_clips(paths.source, paths.transcript, paths.highlights, paths.clips_dir)

        manifest.status = "rendered"
        manifest.paths["clips_dir"] = str(paths.clips_dir)
        write_manifest(paths, manifest)

        print(f"Clips dir:    {paths.clips_dir}")
        for clip in clips:
            print(f"Clip:         {clip.get('clip_path')}")
        return 0
    except Exception as exc:
        manifest.status = "failed"
        manifest.error = str(exc)
        write_manifest(paths, manifest)
        print(f"FAILED: {exc}", file=sys.stderr)
        return 1


def cmd_show_config(_args: argparse.Namespace) -> int:
    cache_root = configure_model_cache()
    payload = {
        "videos_root": str(videos_root()),
        "jobs_dir": str(videos_root() / "jobs"),
        "downloads_dir": str(videos_root() / "downloads"),
        "huggingface_cache": str(cache_root),
        "whisper_models_cache": str(cache_root / "models"),
        "whisper_model": whisper_model(),
        "whisper_device": whisper_device(),
        "render_top_cta_text": render_top_cta_text(),
        "render_top_cta_seconds": render_top_cta_seconds(),
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_transcribe_job(args: argparse.Namespace) -> int:
    job_dir = videos_root() / "jobs" / args.job_id
    transcript = transcribe_audio(
        job_dir / "audio.wav",
        job_dir / "transcript.json",
        job_dir / "subtitles.srt",
        job_dir / "subtitles.ass",
        language=args.language,
    )
    print(f"Transcript: {job_dir / 'transcript.json'}")
    print(f"Subtitles:  {job_dir / 'subtitles.srt'}")
    print(f"Styled:     {job_dir / 'subtitles.ass'}")
    print(f"Segments:   {len(transcript.get('segments', []))}")
    print(f"Language:   {transcript.get('language')}")
    return 0


def cmd_detect_highlights_job(args: argparse.Namespace) -> int:
    job_dir = videos_root() / "jobs" / args.job_id
    result = detect_highlights_file(
        job_dir / "transcript.json",
        job_dir / "highlights.json",
        num_clips=args.num_clips,
        min_seconds=args.min_clip_seconds,
        max_seconds=args.max_clip_seconds,
    )
    print(f"Highlights: {job_dir / 'highlights.json'}")
    print(f"Candidates: {result.get('num_candidates')}")
    print(f"Selected:   {len(result.get('highlights', []))}")
    for index, item in enumerate(result.get("highlights", []), start=1):
        print(
            f"#{index} score={item.get('score')} "
            f"{item.get('start_time')}->{item.get('end_time')} {item.get('title')}"
        )
    return 0


def cmd_render_job(args: argparse.Namespace) -> int:
    job_dir = videos_root() / "jobs" / args.job_id
    clips = render_clips(
        job_dir / "source.mp4",
        job_dir / "transcript.json",
        job_dir / "highlights.json",
        job_dir / "clips",
    )
    print(f"Clips dir: {job_dir / 'clips'}")
    for clip in clips:
        print(f"Clip:      {clip.get('clip_path')}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="youtube-maker")
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_storage = subparsers.add_parser("init-storage", help="Create E:\\videos storage folders.")
    init_storage.set_defaults(func=cmd_init_storage)

    doctor = subparsers.add_parser("doctor", help="Check local tools and Python packages.")
    doctor.set_defaults(func=cmd_doctor)

    show_config = subparsers.add_parser("show-config", help="Print resolved paths.")
    show_config.set_defaults(func=cmd_show_config)

    transcribe_job = subparsers.add_parser("transcribe-job", help="Transcribe an existing job audio.wav.")
    transcribe_job.add_argument("job_id", help="Job folder name under E:\\videos\\jobs.")
    transcribe_job.add_argument("--language", default=None, help="Optional language code, e.g. en or ru.")
    transcribe_job.set_defaults(func=cmd_transcribe_job)

    detect_job = subparsers.add_parser("detect-highlights-job", help="Create highlights.json for an existing job.")
    detect_job.add_argument("job_id", help="Job folder name under E:\\videos\\jobs.")
    detect_job.add_argument("--num-clips", type=int, default=3, help="How many highlights to select.")
    detect_job.add_argument("--min-clip-seconds", type=float, default=20, help="Preferred minimum clip length.")
    detect_job.add_argument("--max-clip-seconds", type=float, default=60, help="Preferred maximum clip length.")
    detect_job.set_defaults(func=cmd_detect_highlights_job)

    render_job = subparsers.add_parser("render-job", help="Render clips for an existing job.")
    render_job.add_argument("job_id", help="Job folder name under E:\\videos\\jobs.")
    render_job.set_defaults(func=cmd_render_job)

    process_url = subparsers.add_parser("process-url", help="Create a job and download a YouTube video.")
    process_url.add_argument("url", help="YouTube URL.")
    process_url.add_argument("--format", type=int, default=720, help="Max source height, default: 720.")
    process_url.add_argument("--dry-run", action="store_true", help="Create job files without downloading.")
    process_url.add_argument("--download-only", action="store_true", help="Stop after source.mp4 is downloaded.")
    process_url.add_argument("--audio-only", action="store_true", help="Stop after audio.wav is extracted.")
    process_url.add_argument("--transcribe-only", action="store_true", help="Stop after transcript/subtitles are generated.")
    process_url.add_argument("--no-render", action="store_true", help="Stop after highlights.json is generated.")
    process_url.add_argument("--language", default=None, help="Optional transcription language code, e.g. en or ru.")
    process_url.add_argument("--num-clips", type=int, default=3, help="How many highlights to select/render.")
    process_url.add_argument("--min-clip-seconds", type=float, default=20, help="Preferred minimum clip length.")
    process_url.add_argument("--max-clip-seconds", type=float, default=60, help="Preferred maximum clip length.")
    process_url.set_defaults(func=cmd_process_url)

    return parser


def main(argv: list[str] | None = None) -> int:
    _configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))
