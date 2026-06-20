# Step 2: минимальный CLI

Дата: 2026-06-13.

## Что сделано

Создан Python CLI-проект `youtube_maker`.

Команды:

```bash
python -m youtube_maker --help
python -m youtube_maker show-config
python -m youtube_maker init-storage
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..." --dry-run
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..."
```

## Хранилище

CLI использует:

```text
E:\videos
```

Путь можно переопределить через:

```env
VIDEOS_ROOT=E:\videos
```

## Job layout

Каждый запуск `process-url` создает папку:

```text
E:\videos\jobs\<job_id>\
```

Внутри:

```text
job.json
source.mp4
audio.wav
transcript.json
subtitles.srt
highlights.json
clips\
```

На Step 2 реально создаются:

```text
job.json
clips\
```

Если установлен `yt-dlp`, команда без `--dry-run` скачает исходник в:

```text
source.mp4
```

## Зависимости

Минимально:

```bash
python -m pip install -r requirements.txt
```

Для будущего local AI pipeline:

```bash
python -m pip install -r requirements-local.txt
```

Отдельно нужен `ffmpeg` в PATH для следующих шагов.

## Проверка

Проверено:

```bash
python -m compileall youtube_maker
python -m youtube_maker --help
python -m youtube_maker show-config
python -m youtube_maker init-storage
python -m youtube_maker process-url "https://www.youtube.com/watch?v=dQw4w9WgXcQ" --dry-run
```

Dry-run создал:

```text
E:\videos\jobs\20260613_133748_dQw4w9WgXcQ\job.json
```

## Текущие ограничения

- `yt-dlp` на машине не найден, поэтому реальное скачивание требует установки зависимостей.
- `ffmpeg` на машине не найден, поэтому нарезка и прожиг субтитров пока невозможны.
- Транскрибация, highlights, субтитры и render будут следующими этапами.

## Следующий шаг

Step 3: добавить download + audio extraction foundation:

- установить/подключить `yt-dlp`;
- проверить реальное скачивание тестового YouTube-видео;
- добавить проверку `ffmpeg`;
- извлекать `audio.wav`;
- обновлять `job.json` статусами `downloaded` и `audio_extracted`.

