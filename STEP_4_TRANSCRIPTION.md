# Step 4: transcription + subtitles

Дата: 2026-06-13.

## Что сделано

Добавлена локальная транскрибация через `faster-whisper`.

Pipeline теперь умеет:

- хранить Hugging Face / Whisper cache в `E:\videos`;
- скачивать модель Whisper в `E:\videos\cache\huggingface\models`;
- распознавать `audio.wav`;
- писать `transcript.json`;
- писать `subtitles.srt`;
- писать стильные `subtitles.ass` для будущего burned-in render;
- определять язык;
- запускать транскрибацию отдельной командой для существующего job.

## Cache layout

Модели и кеши лежат тут:

```text
E:\videos\cache\huggingface\
  hub\
  models\
  transformers\
```

Проверенная модель:

```text
E:\videos\cache\huggingface\models\models--Systran--faster-whisper-base
```

## Настройки

В `.env.example` добавлены:

```env
HF_HOME=E:\videos\cache\huggingface
HUGGINGFACE_HUB_CACHE=E:\videos\cache\huggingface\hub
TRANSFORMERS_CACHE=E:\videos\cache\huggingface\transformers
HF_HUB_DISABLE_SYMLINKS_WARNING=1
LOCAL_WHISPER_MODEL=base
LOCAL_WHISPER_DEVICE=auto
```

## Команды

Показать конфиг:

```bash
python -m youtube_maker show-config
```

Транскрибировать существующий job:

```bash
python -m youtube_maker transcribe-job 20260613_134142_jNQXAC9IVRw --language en
```

Полный текущий pipeline:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..." --format 360
```

Остановиться после audio:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..." --format 360 --audio-only
```

## Проверенный результат

Для job:

```text
E:\videos\jobs\20260613_134142_jNQXAC9IVRw
```

Созданы:

```text
transcript.json
subtitles.srt
subtitles.ass
```

Результат:

```text
Segments: 2
Language: en
Model: base
Device: cpu
```

## Текущие ограничения

- `base` модель быстрая, но не самая точная.
- Для русских/длинных видео может быть лучше `small` или `medium`.
- На CPU длинные видео будут обрабатываться медленно.
- Word-by-word субтитров пока нет, только сегментные `.srt`.
- Субтитры пока не прожигаются в `.mp4`; это будет на render-шаге.

## Следующий шаг

Step 5: highlight detection.

Нужно добавить:

- чтение `transcript.json`;
- простой локальный highlight detector без API;
- сохранение `highlights.json`;
- fallback на LLM позже;
- выбор 3 фрагментов по 20-60 секунд.
