# AGENTS.md

## Local Instructions

Follow the shared RTK instruction:

```text
@C:\Users\Relarek\.codex\RTK.md
```

In this workspace, prefix shell commands with `rtk` when possible.

Workspace:

```text
G:\youtube maker
```

Video/model storage:

```text
E:\videos
```

Do not store downloaded videos, rendered clips, Whisper models, or heavy cache files inside the repo.

## Project Summary

This project is a local YouTube-to-Shorts/TikTok generator.

Goal:

```text
YouTube URL
  -> download source video
  -> extract audio
  -> transcribe speech locally
  -> detect interesting highlights
  -> render vertical 9:16 clips
  -> burn styled subtitles into MP4
```

Current product shape: Python CLI MVP.

Future product shape: Telegram bot first, then possibly web/SaaS.

## Current Working Pipeline

Main command:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..." --format 360 --num-clips 3
```

Tested command:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=jNQXAC9IVRw" --format 360 --language en --num-clips 1 --min-clip-seconds 5 --max-clip-seconds 20
```

Known working output:

```text
E:\videos\jobs\20260613_135959_jNQXAC9IVRw\
  source.mp4
  audio.wav
  transcript.json
  subtitles.srt
  subtitles.ass
  highlights.json
  clips\
    clip_01.ass
    clip_01.mp4
    render_result.json
```

The rendered clip is vertical:

```text
1080x1920
9:16
H.264
AAC
burned-in captions
hook title at top
```

## Available CLI Commands

```bash
python -m youtube_maker --help
python -m youtube_maker doctor
python -m youtube_maker show-config
python -m youtube_maker init-storage
python -m youtube_maker transcribe-job <job_id>
python -m youtube_maker detect-highlights-job <job_id>
python -m youtube_maker render-job <job_id>
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..."
```

Useful stop flags:

```bash
--download-only
--audio-only
--transcribe-only
--no-render
```

Useful tuning flags:

```bash
--format 360
--language en
--language ru
--num-clips 3
--min-clip-seconds 20
--max-clip-seconds 60
```

## Dependencies

Minimal dependencies are in:

```text
requirements.txt
```

Local AI dependencies are in:

```text
requirements-local.txt
```

Currently expected `doctor` output should show OK for:

```text
python-dotenv
yt-dlp
imageio-ffmpeg
faster-whisper
ffmpeg
```

`ffmpeg` is provided through `imageio-ffmpeg`, so system ffmpeg is not required.

## Model Cache

Whisper/faster-whisper cache is intentionally stored in:

```text
E:\videos\cache\huggingface
```

Known downloaded model:

```text
E:\videos\cache\huggingface\models\models--Systran--faster-whisper-base
```

Relevant env settings in `.env.example`:

```env
VIDEOS_ROOT=E:\videos
HF_HOME=E:\videos\cache\huggingface
HUGGINGFACE_HUB_CACHE=E:\videos\cache\huggingface\hub
TRANSFORMERS_CACHE=E:\videos\cache\huggingface\transformers
HF_HUB_DISABLE_SYMLINKS_WARNING=1
LOCAL_WHISPER_MODEL=base
LOCAL_WHISPER_DEVICE=auto
```

## Important Files

Core code:

```text
youtube_maker/cli.py
youtube_maker/config.py
youtube_maker/dependencies.py
youtube_maker/downloader.py
youtube_maker/media.py
youtube_maker/transcriber.py
youtube_maker/highlights.py
youtube_maker/renderer.py
youtube_maker/storage.py
```

Docs:

```text
PLAN.md
RESEARCH.md
VIRAL_CLIPS_PLAN.md
STEP_1_DECISION.md
STEP_2_CLI.md
STEP_3_DOWNLOAD_AUDIO.md
STEP_4_TRANSCRIPTION.md
STEP_5_HIGHLIGHTS_RENDER.md
```

Reference clone:

```text
references/AI-Youtube-Shorts-Generator/
```

This is only a reference. Do not blindly copy it into the project.

## Current Caption Behavior

Captions are generated as:

```text
subtitles.srt
subtitles.ass
clips/clip_XX.ass
```

Rendered clips burn `clip_XX.ass` into the video.

Caption style:

- 1080x1920 ASS canvas;
- large white bold text;
- thick black outline;
- bottom safe margin;
- maximum 1-2 lines;
- frequent caption changes;
- about 3-5 words per caption event;
- important words highlighted with yellow/cyan text styling;
- top hook title for the first 2.8 seconds.

## Current Highlight Detection

Current highlight detection is local and heuristic, no API.

It scores:

- clip duration fit;
- speech density;
- hook keywords;
- emotion markers like `!`, `?`, repeated words;
- overlap suppression.

This is only MVP quality. It is not yet the final "viral" selector.

## Next Best Steps

1. Add LLM highlight provider.
   - Keep current `local` detector as fallback.
   - Add `HIGHLIGHT_PROVIDER=openai`.
   - Add `OPENAI_API_KEY` and `OPENAI_MODEL`.
   - Ask the LLM for JSON: title, start_time, end_time, score, hook_sentence, virality_reason.

2. Improve captions further.
   - True word-by-word timestamps.
   - Karaoke-style current-word highlight.
   - Better line balancing.
   - Optional colored background boxes behind key words.

3. Improve crop.
   - Smart crop around face/motion.
   - Fallback blurred background for horizontal videos where center crop is bad.

4. Improve video feel.
   - Audio normalization.
   - Pause removal / jump cuts.
   - Punch-in zoom on key moments.

5. Build Telegram bot.
   - User sends YouTube URL.
   - Bot reports status.
   - Bot returns rendered `clip_XX.mp4`.

## Notes For Next Agent

- The user writes in Russian with typos; answer in Russian unless they ask otherwise.
- Be proactive and implement, not just propose.
- Keep video outputs in `E:\videos`.
- Do not commit or initialize git unless asked.
- The project currently has no git repo.
- Use `apply_patch` for file edits.
- After edits, run:

```bash
rtk powershell -NoProfile -Command "python -m compileall youtube_maker"
rtk powershell -NoProfile -Command "python -m youtube_maker doctor"
```

For end-to-end smoke test:

```bash
rtk powershell -NoProfile -Command "python -m youtube_maker process-url 'https://www.youtube.com/watch?v=jNQXAC9IVRw' --format 360 --language en --num-clips 1 --min-clip-seconds 5 --max-clip-seconds 20"
```

