# Viral clips quality plan

Дата: 2026-06-13.

## Почему сейчас "нет субтитров" на видео

На Step 4 субтитры уже создаются, но как отдельные файлы:

```text
subtitles.srt
subtitles.ass
```

Они пока не прожжены внутрь `.mp4`, потому что render-клипов еще не сделан. Burned-in subtitles появятся на render-шаге, когда `ffmpeg` будет собирать финальные `clip_01.mp4`, `clip_02.mp4`, `clip_03.mp4`.

Важно: для финального видео лучше использовать не SRT, а ASS. ASS дает стиль: крупный шрифт, обводку, тень, позицию и safe margins.

## Что делает нарезку более вирусной

Основные правила из ресерча:

- hook должен быть в первые 1-3 секунды;
- клип должен быть standalone: понятен без контекста полного видео;
- вертикальный формат 9:16 обязателен;
- captions/text overlays помогают удержанию, особенно если звук выключен;
- текст на экране должен быть коротким и легко читаемым;
- темп важнее "красивой" длинной мысли;
- начало и конец нельзя резать посреди фразы;
- лучше 20-60 секунд для MVP, 45-90 секунд для плотных историй;
- ролик должен иметь одну ясную эмоцию или обещание: удивление, конфликт, польза, смешной момент, сильное мнение.

## Улучшения для нашего продукта

### 1. Субтитры

MVP+:

- генерировать `subtitles.ass`;
- крупный белый bold-текст;
- черная обводка;
- нижняя позиция, но выше UI-зон TikTok/Shorts;
- максимум 1-2 строки;
- максимум около 5 слов на caption event;
- частая смена captions вместо длинных абзацев;
- подсветка важных слов желто-бирюзовой заливкой текста;
- не перекрывать лицо, если smart crop найдет лицо.

Следующий уровень:

- word-by-word karaoke captions;
- подсветка текущего слова желтым;
- автоматическая разбивка длинных фраз на короткие caption chunks;
- разные caption presets: `clean`, `viral`, `podcast`, `gaming`.

### 2. Hook title

Для каждого клипа генерировать короткий title overlay:

```text
NOBODY TALKS ABOUT THIS
THIS CHANGES EVERYTHING
THE REAL REASON
```

Для русского:

```text
ВОТ В ЧЕМ ОШИБКА
ЭТО НИКТО НЕ ПОНИМАЕТ
САМАЯ ВАЖНАЯ МЫСЛЬ
```

Title должен жить первые 2-3 секунды и не дублировать дословно субтитры.

### 3. Highlight scoring

Каждый candidate получает баллы:

- `hook_score` - сильное начало;
- `emotion_score` - эмоции, конфликт, смех, удивление;
- `density_score` - мало воды, много смысла;
- `standalone_score` - понятен без контекста;
- `clip_length_score` - нормальная длина;
- `ending_score` - есть завершение мысли;
- `visual_score` - движение, смена сцены, лицо, action.

Итог:

```text
viral_score = hook + emotion + density + standalone + ending + visual
```

### 4. Видео-качество

Render target:

```text
1080x1920
H.264
AAC
30 fps или source fps
CRF 18-20
faststart
```

Для горизонтального видео:

- smart crop по лицу/движению;
- fallback: center crop;
- если кадр плохо кропается, можно использовать blurred background + foreground fit.

### 5. Retention edits

Добавить после базового render:

- мягкий punch-in zoom на важных фразах;
- jump cuts по паузам;
- удаление слишком длинных тишин;
- короткий zoom/flash transition при смене мысли;
- audio normalization.

## Что поменяли сейчас

Добавлена генерация:

```text
subtitles.ass
```

Стиль:

- `PlayResX=1080`, `PlayResY=1920`;
- font size 86;
- bold;
- white text;
- black outline;
- bottom safe margin.
- короткие caption events по 3-5 слов;
- важные слова выделяются цветом и более толстым outline.

Это подготовка к будущему `ffmpeg` render:

```bash
ffmpeg -i clip_raw.mp4 -vf "ass=subtitles.ass" clip_final.mp4
```

## Следующие инженерные шаги

1. Сделать highlight detector.
2. Сохранить `highlights.json`.
3. Нарезать raw clips.
4. Прожечь `subtitles.ass` в каждый clip.
5. Добавить title overlay/hook overlay.
6. Добавить 1080x1920 export preset.
7. Проверить клипы глазами.
