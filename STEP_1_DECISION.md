# Step 1: выбор базы и хранилища

Дата: 2026-06-13.

## Решение

Не форкаем `SamurAIGPT/AI-Youtube-Shorts-Generator` целиком как основу проекта.

Используем его как главный технический референс и берем идеи:
- структура pipeline;
- local mode через `yt-dlp`, `faster-whisper`, `ffmpeg`, `opencv`;
- LLM prompt для поиска viral highlights;
- dedupe highlights;
- JSON-формат результата;
- CLI-подход.

Причины не копировать целиком:
- в скачанной копии нет файла `LICENSE`, хотя README заявляет MIT;
- local mode не прожигает субтитры в финальный ролик;
- default mode завязан на внешний MuAPI;
- нам нужен свой storage layout под `E:\videos`;
- проще сделать маленькое контролируемое ядро, чем чистить чужой проект.

## Проверенный кандидат

Локально скачан референс:

```text
references/AI-Youtube-Shorts-Generator/
```

GitHub:

```text
https://github.com/samuraigpt/ai-youtube-shorts-generator
```

Что найдено:
- `main.py` - CLI entrypoint;
- `shorts_generator/pipeline.py` - orchestration;
- `shorts_generator/local/downloader.py` - YouTube/local file input через `yt-dlp`;
- `shorts_generator/local/transcriber.py` - `faster-whisper` + SRT cache;
- `shorts_generator/local/clipper.py` - `ffmpeg` cut + OpenCV face-aware vertical crop;
- `shorts_generator/highlights.py` - prompt/scoring/dedupe для highlights;
- `requirements-local.txt` - зависимости локального режима.

## Хранилище видео

Рабочая папка создана:

```text
E:\videos
```

Предлагаемый layout:

```text
E:\videos\
  downloads\
    source_<youtube_id>.mp4
  jobs\
    <job_id>\
      source.mp4
      audio.wav
      transcript.json
      subtitles.srt
      highlights.json
      clips\
        clip_01.mp4
        clip_02.mp4
        clip_03.mp4
  cache\
    whisper\
  logs\
```

Для MVP все скачанные и сгенерированные видео должны жить внутри `E:\videos`, а не в папке проекта.

## Базовый стек после шага 1

Для CLI-прототипа:
- Python 3.10+;
- `yt-dlp`;
- `ffmpeg`;
- `faster-whisper`;
- OpenAI/Gemini/Ollama adapter для выбора highlights;
- свой renderer субтитров через `.srt`/`.ass` + `ffmpeg`.

## Следующий шаг

Step 2: сделать минимальный CLI-проект.

Цель команды:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..."
```

Ожидаемый результат:

```text
E:\videos\jobs\<job_id>\
  source.mp4
  transcript.json
  subtitles.srt
  highlights.json
  clips\
    clip_01.mp4
    clip_02.mp4
    clip_03.mp4
```

