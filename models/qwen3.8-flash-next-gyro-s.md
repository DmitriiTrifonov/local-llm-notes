---
title: "Qwen3.8-Flash-Next Gyro-S (Strata SSD-streaming)"
date: 2026-12-22
family: "Qwen3.8-Flash-Next"
params: "~180B (MoE + PLE, trellis-coded Gyro-S)"
quant: "Gyro-S (TQ1_0 / TQK6 / TQK7)"
engine: "Strata 0.1.85-metal (flash_next)"
context_length: "262K native (32K tested)"
source: "agentionai/Qwen3.8-Flash-Next-Gyro-GGUF"
tags: [model, qwen38, flash-next, gyro, strata, ssd-streaming]
---

# Qwen3.8-Flash-Next Gyro-S

## Кратко

- **Источник:** `agentionai/Qwen3.8-Flash-Next-Gyro-GGUF` (`Qwen3.8-Flash-Next-Gyro-S-TQ1_0.gguf`)
- **Формат / квантизация:** trellis-coded `Gyro-S` (`29.7 GB` модель + `28.8 GB` встроенная PLE/n-gram таблица)
- **Размер на диске / в памяти:** `58.5 GB` (один файл) + `1.5 GB` pack; в `STRATA_METAL_STREAM=1` на 48 GB Unified Memory — **`0.0 MB` нового свопа**
- **Назначение:** проверка запуска модели крупнее 48 GB через SSD-стриминг экспертов и PLE-таблицы в `Strata`

## Ключевые результаты

- **HTTP API (`32K`, `int8 KV`, `--ple-io direct`, no-spec):**
  - `short (601 tok)`: `eff_pp = 594.7 t/s`, **`tg = 31.41 t/s`**
  - `medium (4.1K)`: `eff_pp = 709.6 t/s`, **`tg = 33.06 t/s`**
  - `long (16.2K)`: **`eff_pp = 712.0 t/s`**, **`tg = 33.37 t/s`** (ноль просадки!)
  - Prefix cache (`16K`): `22.88s → 612.1 ms` (**`37.38×`**), **`tg = 35.45 t/s`** (пик `41.4 t/s`)
- **`Eval Suite v1` (16 задач, `max_tokens=4096`):** **`13/16 (81.2%)`** (`coding 5/6`, `ifeval 3/4`, `math_logic 3/4`, `extraction 2/2`) — **0 обрезок `finish=length`**!
- **`Agent Suite v1` (`pi`, timeout 240s):** **`6/6 (100.0%)`**, **`452.73s`**, `53` turns, `49` tools, **`2` tool errors**, `swap_d ≤ 0`.

## Плюсы / ограничения

### Плюсы
- Работает на 48 GB Mac при размере файла `58.5 GB` **без свопа** и **быстрее dense `Muse-Glimmer-1.5-30B` (`24.7 t/s`)** и `Gemma 4 31B-it + MTP` (`17.2–29.3 t/s`).
- Абсолютно ровная скорость от `4K` до `16K` (`710–712 t/s` prefill, `33.1–33.4 t/s` decode).
- Отличная лаконичность (все 16 задач `Eval Suite v1` завершились по `stop`).

### Минусы / ограничения
- Требует **не** передавать `--spec 2` без скачанного MTP-файла (иначе `SIGSEGV`).
- Чуть ниже точность, чем у `Qwen4-35B-A3B` (`13/16` vs `15/16`: `66` вместо `67` на `math_combinatorics`, пропуск `'Flash Attention'`, `UnboundLocalError` в `code_expr_eval`).

## Ссылки

- Отчёт: [`benchmarks/2026-12-22-strata-ssd-streaming-gyro-s.md`](../benchmarks/2026-12-22-strata-ssd-streaming-gyro-s.md)
- Воспроизведение и артефакты: [`benchmarks/artifacts/2026-12-22-strata-gyro-s/reproduce.md`](../benchmarks/artifacts/2026-12-22-strata-gyro-s/reproduce.md)
