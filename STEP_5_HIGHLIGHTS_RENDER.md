# Step 5: highlights + rendered clips

Дата: 2026-06-13.

## Что сделано

Добавлен первый end-to-end MVP:

```text
YouTube URL
  -> source.mp4
  -> audio.wav
  -> transcript.json
  -> subtitles.srt
  -> subtitles.ass
  -> highlights.json
  -> clips/clip_01.mp4
```

Теперь команда может сразу выдать готовый вертикальный `.mp4`.

## Новые команды

Выбрать highlights для существующего job:

```bash
python -m youtube_maker detect-highlights-job 20260613_135959_jNQXAC9IVRw
```

Отрендерить клипы для существующего job:

```bash
python -m youtube_maker render-job 20260613_135959_jNQXAC9IVRw
```

Полный pipeline:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..." --format 360 --num-clips 3
```

Для короткого теста:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=jNQXAC9IVRw" --format 360 --language en --num-clips 1 --min-clip-seconds 5 --max-clip-seconds 20
```

## Render preset

Текущий render:

- 1080x1920;
- 9:16;
- H.264;
- AAC;
- CRF 18;
- `+faststart`;
- burned-in ASS captions;
- captions максимум 1-2 строки;
- captions часто меняются, примерно по 3-5 слов;
- важные слова подсвечиваются цветом;
- top hook title первые 2.8 секунды;
- center crop.

## Проверенный результат

Job:

```text
E:\videos\jobs\20260613_135959_jNQXAC9IVRw
```

Файлы:

```text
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

Статус:

```json
{
  "status": "rendered"
}
```

Проверка `clip_01.mp4`:

```text
Duration: 18.60s
Video: h264, 1080x1920, DAR 9:16
Audio: aac, 44100 Hz, stereo
```

## Как выбираются highlights сейчас

Пока без API, локальная эвристика:

- нормальная длина фрагмента;
- плотность слов;
- hook-слова;
- эмоции через `!`, `?`, повторы;
- отсутствие сильного overlap между выбранными фрагментами.

Это базовая версия. Она нужна, чтобы pipeline работал без API.

## Что нужно улучшить дальше

1. LLM highlight detection.
2. Word-by-word captions.
3. Smart crop по лицу/движению.
4. Удаление пауз и jump cuts.
5. Audio normalization.
6. Preview/contact sheet для ручной проверки.
7. Telegram bot, который возвращает готовые `clip_XX.mp4`.
