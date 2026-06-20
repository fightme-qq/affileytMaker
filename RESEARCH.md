# Research: open-source база для YouTube -> Shorts/TikTok

Дата ресерча: 2026-06-13.

## Вывод

Самый сильный путь: не писать все с нуля, а взять за основу существующий MIT-проект для пайплайна нарезки и адаптировать его под наш продукт.

Лучший кандидат для ядра: `SamurAIGPT/AI-Youtube-Shorts-Generator`.

Лучший кандидат для будущего SaaS-интерфейса: `SamurAIGPT/ai-clipping-generator` или `mutonby/openshorts`.

Для первого MVP я бы не копировал большой SaaS целиком. Лучше взять идеи и отдельные куски из open-source проектов, а у нас сделать чистый CLI/backend-пайплайн. Потом поверх него подключить Telegram-бота.

## Главные open-source кандидаты

### 1. SamurAIGPT/AI-Youtube-Shorts-Generator

Ссылка: https://github.com/samuraigpt/ai-youtube-shorts-generator

Лицензия: MIT.

Что умеет:
- YouTube URL на вход;
- LLM highlight detection;
- Whisper transcription;
- auto vertical cropping;
- локальный режим через `yt-dlp`, `faster-whisper`, `ffmpeg`/`opencv`;
- JSON/API output;
- позиционируется как open-source альтернатива Opus Clip, Vidyo.ai, Klap, SubMagic.

Что можно взять:
- структуру пайплайна;
- промпт/логику highlight ranking;
- формат JSON результата;
- ffmpeg-команды для вертикального экспорта;
- идеи для CLI.

Риск:
- часть README продвигает внешний API, надо смотреть код и отделить реально локальные бесплатные части от API-зависимых.

Вердикт: лучший кандидат для копирования/форка.

### 2. mutonby/openshorts

Ссылка: https://github.com/mutonby/openshorts

Лицензия: MIT.

Что умеет:
- self-hosted AI video platform;
- Clip Generator;
- AI Shorts с UGC-актерами;
- YouTube Studio;
- Docker;
- no watermarks/no limits.

Что можно взять:
- идеи архитектуры self-hosted платформы;
- Docker/deploy-подход;
- UI/UX для будущей веб-версии;
- модульность: clip generator отдельно от остальных инструментов.

Риск:
- шире нашей задачи, может быть слишком тяжелым для MVP.

Вердикт: хороший ориентир для версии 2, но не стартовая база.

### 3. jipraks/yt-short-clipper

Ссылка: https://github.com/jipraks/yt-short-clipper

Лицензия: MIT.

Что умеет:
- long-form YouTube -> short-form content;
- фокус на podcasts/interviews/vlogs;
- запуск одной командой.

Что можно взять:
- CLI-подход;
- обработку YouTube-ссылок;
- структуру команд;
- идеи для простого пользовательского flow.

Риск:
- надо проверить качество кода и активность проекта.

Вердикт: полезный второй пример для сравнения с SamurAIGPT.

### 4. SamurAIGPT/ai-clipping-generator

Ссылка: https://github.com/SamurAIGPT/ai-clipping-generator

Лицензия: MIT.

Что умеет:
- production-ready Next.js SaaS;
- YouTube extraction;
- async AI highlight detection;
- auth;
- credits/billing;
- media persistence;
- PostgreSQL;
- Stripe;
- NextAuth.

Что можно взять:
- структуру SaaS;
- схему БД;
- страницы авторизации/архива клипов;
- billing/credits, если пойдем в платный продукт.

Риск:
- для MVP слишком много лишнего;
- всего около 10 коммитов на момент ресерча, надо внимательно смотреть зрелость.

Вердикт: брать не сейчас, но держать как шаблон веб/SaaS-версии.

### 5. Aseiel/VideoHighlighter

Ссылка: https://github.com/Aseiel/VideoHighlighter

Лицензия: AGPL-3.0.

Что умеет:
- scene detection;
- motion detection;
- audio peaks;
- object/action detection;
- transcript analysis;
- subtitles через Whisper;
- GUI.

Что можно взять:
- идеи скоринга интересных моментов;
- подход к анализу сцены/движения/аудиопиков;
- список зависимостей для visual analysis.

Риск:
- AGPL-3.0. Если копировать код в наш сервис, придется открывать исходники производного проекта при сетевом использовании. Для коммерческого закрытого SaaS это неудобно.

Вердикт: код не копировать в закрытый продукт, но идеи изучить.

## Полезные библиотеки и инструменты

### Download

`yt-dlp`

Ссылка: https://github.com/yt-dlp/yt-dlp

Лицензия: Unlicense, но bundled executables могут включать GPLv3+ зависимости. Безопаснее использовать как Python dependency/CLI и фиксировать лицензионные заметки.

Зачем:
- скачивание YouTube-видео;
- получение метаданных;
- выбор формата/качества;
- извлечение аудио.

### Video processing

`ffmpeg`

Зачем:
- нарезка;
- crop/scale 9:16;
- audio normalization;
- burned-in subtitles;
- кодирование MP4.

Важно: по производительности лучше держаться ближе к `ffmpeg`, а не делать тяжелую обработку через MoviePy.

### Transcription

`faster-whisper`

Ссылка: https://github.com/SYSTRAN/faster-whisper

Лицензия: MIT.

Зачем:
- локальная быстрая транскрибация;
- CPU/GPU режимы;
- подходит для MVP без оплаты за каждую минуту.

`WhisperX`

Ссылка: https://github.com/m-bain/whisperX

Зачем:
- word-level timestamps;
- diarization;
- лучше для красивых word-by-word subtitles.

Риск:
- сложнее зависимости;
- может быть тяжелее в установке;
- diarization часто требует Hugging Face/pyannote условий.

### Silence/action helpers

`auto-editor`

Ссылка: https://github.com/WyattBlue/auto-editor

Лицензия: Unlicense.

Зачем:
- анализ loudness/silence;
- можно использовать идеи для удаления пауз и scoring динамики.

## Что можно "бесплатно скопировать"

Практически безопасно для копирования/форка при сохранении license notice:
- `SamurAIGPT/AI-Youtube-Shorts-Generator` - MIT;
- `mutonby/openshorts` - MIT;
- `jipraks/yt-short-clipper` - MIT;
- `SamurAIGPT/ai-clipping-generator` - MIT;
- `faster-whisper` - MIT;
- `auto-editor` - Unlicense;
- `yt-dlp` - Unlicense, но внимательно с bundled binary.

Не копировать напрямую в закрытый коммерческий продукт без осознанного решения:
- `Aseiel/VideoHighlighter` - AGPL-3.0.

## Полезные Codex skills для проекта

Из доступных локальных skills нам пригодятся:

- `rtk-cli` - уже включен инструкцией проекта, использовать для компактных команд и тестов;
- `browser:control-in-app-browser` - когда появится веб-интерфейс, проверять локальный UI, скриншоты и клики;
- `local-device-preview` - если будем делать веб-редактор с предпросмотром мобильных форматов;
- `openai-docs` - если будем подключать OpenAI API для highlight detection/transcription и нужны актуальные параметры моделей;
- `github:yeet` - когда дойдем до публикации ветки/PR.

## Предлагаемый план после ресерча

1. Склонировать/изучить `SamurAIGPT/AI-Youtube-Shorts-Generator`.
2. Посмотреть, насколько реально работает локальный режим без платного API.
3. Выписать:
   - зависимости;
   - команды запуска;
   - формат транскрипта;
   - формат highlights;
   - ffmpeg-фильтры;
   - промпт для LLM.
4. Решить: форкаем как основу или пишем свое ядро, копируя только идеи.
5. Для нашего проекта начать с маленького CLI:

```bash
python -m youtube_maker process-url "https://www.youtube.com/watch?v=..."
```

## Рекомендация

Не копировать большой SaaS сразу. Сделать аккуратнее:

- взять `AI-Youtube-Shorts-Generator` как главный референс;
- сделать у нас минимальное ядро на Python;
- `yt-dlp + faster-whisper + ffmpeg` как базовая бесплатная связка;
- LLM для выбора моментов вынести интерфейсом, чтобы можно было переключать OpenAI/Gemini/Ollama;
- Telegram-бот подключить после рабочего CLI.

## Step 1 result

Референс `SamurAIGPT/AI-Youtube-Shorts-Generator` скачан локально в:

```text
references/AI-Youtube-Shorts-Generator/
```

Решение: не форкать целиком, а использовать как технический референс. Причины:

- в локальной копии нет отдельного `LICENSE` файла;
- default mode завязан на MuAPI;
- local mode полезен, но не закрывает наше требование с готовыми burned-in субтитрами;
- нам нужен свой storage layout под `E:\videos`.

Рабочее хранилище создано:

```text
E:\videos
```
