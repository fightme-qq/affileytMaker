# Step 3: download + audio extraction

Дата: 2026-06-13.

## Что сделано

Добавлен следующий слой CLI-пайплайна:

- команда `doctor` для проверки локальных зависимостей;
- установка минимальных Python-зависимостей;
- bundled `ffmpeg` через `imageio-ffmpeg`;
- скачивание YouTube-видео через `yt-dlp`;
- merge video/audio в `source.mp4`;
- извлечение `audio.wav`;
- обновление `job.json` статусами пайплайна.

## Команды

Проверка окружения:

```bash
python -m youtube_maker doctor
```

Скачать только исходник:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..." --download-only --format 360
```

Скачать и извлечь audio:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..." --format 360
```

## Проверенный результат

Команда:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=jNQXAC9IVRw" --format 360
```

Создала:

```text
E:\videos\jobs\20260613_134142_jNQXAC9IVRw\
  clips\
  audio.wav
  job.json
  source.mp4
```

Размеры:

```text
source.mp4  533931 bytes
audio.wav   610112 bytes
```

`job.json` получил статус:

```json
{
  "status": "audio_extracted"
}
```

## Dependency status

После установки:

```text
python-dotenv   OK
yt-dlp          OK
imageio-ffmpeg  OK
yt-dlp          OK
ffmpeg          OK
```

## Замечание по YouTube

`yt-dlp` выдает предупреждение:

```text
No supported JavaScript runtime could be found.
```

Скачивание тестового видео при этом прошло. Если позже начнут попадаться ролики, которые требуют JS challenge/signature extraction, нужно будет поставить Node.js, Deno или другой runtime, поддерживаемый `yt-dlp`.

## Следующий шаг

Step 4: transcription foundation.

Нужно добавить:

- `faster-whisper`;
- команду/этап транскрибации `audio.wav -> transcript.json`;
- автоопределение языка;
- генерацию `subtitles.srt`;
- кеширование транскрипта;
- статус `transcribed` в `job.json`.

