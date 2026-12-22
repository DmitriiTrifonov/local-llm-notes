---
title: "Gemma 4 26B-A4B-it (GGUF UD-Q4_K_XL)"
date: 2026-12-22
family: "Gemma 4"
params: "26B total / 4B active (MoE)"
quant: "UD-Q4_K_XL"
engine: "llama.cpp 1.2.0"
context_length: "256K native (32K tested)"
source: "unsloth/gemma-4-26B-A4B-it-GGUF"
tags: [model, gemma4, moe, gguf, llama-cpp]
---

# Gemma 4 26B-A4B-it

## Кратко

- **Источник:** `unsloth/gemma-4-26B-A4B-it-GGUF` (`gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf`, плюс скачан `mtp-gemma-4-26B-A4B-it.gguf` `461.8 MB`, пока не тестировался отдельно)
- **Формат / квантизация:** `UD-Q4_K_XL` (текстовый режим `--no-mmproj`)
- **Размер на диске / в памяти:** `17.0 GB` на диске; RSS `16.9 GiB` (старт) / `19.5 GiB` (после `standard` HTTP-бенчмарка), swap `0.0 MB`
- **Назначение:** быстрый локальный MoE с длинным контекстом (`256K`), reasoning и агентскими задачами

## Команда / конфиг запуска

```bash
G26_DIR="$HOME/.cache/huggingface/hub/models--unsloth--gemma-4-26B-A4B-it-GGUF/snapshots/c099eb48e663fd284577b04978a94ffccb261841"
llama-server -m "$G26_DIR/gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf" \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics
```

## Параметры сэмплинга (проверенные в прогоне)

- `temperature`: `0.0`
- `max_tokens`: `128` (HTTP API) / `4096` (`Eval Suite v1`)

## Впечатления

### Плюсы
- **Очень комфортный след в памяти:** `16.9–19.5 GiB` RSS на `32K` (`q8_0` KV), `0 MB` нового свопа — легко остаётся место под ОС, IDE и другие кванты (вплоть до `Q8_0` `26.9 GB`).
- **Хорошая скорость MoE на `llama.cpp 1.2.0`:** `53.9 t/s` (`short`), `49.2 t/s` (`4K`, `eff_pp 1 288 t/s`), `42.3 t/s` (`17K`, `1 195 t/s`), prefix cache ускоряет `17K` в **`54.2×`** (`13.86s → 255.8 ms`).
- **Сильная агентская работа:** `Agent Suite v1` (`pi`): **`6/6 (100.0%)`** за **`382.46s`** (`59` turns, `53` tools, `5` tool errors, `swap_d ≤ 0`).

### Минусы / ограничения
- **Склонна к overthinking в дефолтном thinking-режиме:** на `Eval Suite v1` (`max_tokens=4096`) набрала **`10/16 (62.5%)`**, причём **все 6 провалов** — это `finish=length` (обрезка на `4096` выходных токенах). Среди задач, которые успели завершиться (`finish=stop`), ошибок логики или синтаксиса не было.
- **Просадка генерации с длиной контекста:** `53.9 t/s` (`592 tok`) → `49.2 t/s` (`4.3K`) → `42.3 t/s` (`17K`), в отличие от гибрида `Qwen4-35B-A3B` (который держит ~`52.5 t/s` без просадки).

## Где хорошо себя показала

- Локальный агент в `pi` на `32K` контексте (`6/6`, `0 MB` swap).
- Быстрый интерактивный кодинг и экстракция, если поднять лимит `max_tokens` (например, `≥ 8192`) или ограничить reasoning.

## Ссылки

- Артефакты: [`benchmarks/artifacts/2026-12-22-model-pool/gemma-4-26b-a4b-ud-q4kxl/`](../benchmarks/artifacts/2026-12-22-model-pool/gemma-4-26b-a4b-ud-q4kxl/)
- Инструкция воспроизведения: [`benchmarks/artifacts/2026-12-22-model-pool/reproduce.md`](../benchmarks/artifacts/2026-12-22-model-pool/reproduce.md)
