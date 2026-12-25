---
title: "gpt-oss-20b (MXFP4)"
params: "20.91B total / 3.6B active (MoE)"
quant: "MXFP4 (11.27 GiB)"
engine: "llama.cpp 1.2.0"
tags: [model, moe, mxfp4, harmony, coding, fast]
---

# `gpt-oss-20b` (нативный `MXFP4`)

- **Репозиторий:** `ggml-org/gpt-oss-20b-GGUF` (`gpt-oss-20b-MXFP4.gguf`, `11.27 GiB`)
- **Архитектура:** MoE `20.91B` total / `3.6B` active, нативная квантизация **`MXFP4`**, Harmony format.
- **Отчёт:** [benchmarks/2026-12-25-gpt-oss-20b-mxfp4.md](../benchmarks/2026-12-25-gpt-oss-20b-mxfp4.md)

## Результаты на Apple M5 Pro (48 GB, `-c 65536 -fa on -ctk q8_0 -ctv q8_0`)

- **Память:** **`12.3–12.9 GiB` RSS**, `0 MB` нового swap.
- **Скорость (`llama-bench`):** `pp512 = 2 002.8 t/s`, `pp4096 = 1 894.8 t/s`, `tg128 = 88.2 t/s` (`70.6 t/s` @ `16K`).
- **HTTP API:** `85.3 t/s` short, `84.2 t/s` @ `4K`, `74.0 t/s` @ `16K` (`1 494 t/s` pp, warm `203.9 ms` = `44.5×`).
- **`Eval Suite v1`:** **`15 / 16 (93.8%)`** (`coding 6/6`, `ifeval 4/4`, `extraction 2/2`, `math_logic 3/4`).
- **`Agent Suite v1 (pi)`:** **`6 / 6 (100%)`** за **`178.75s`**, но **`17 / 91` поведенческих ошибок** в `bash`/`edit` (`0` ошибок парсинга Harmony-формата; `97` ходов).

## Вердикт

Очень лёгкая, быстрая и качественная модель для локальных задач и быстрых вопросов (`12.9 GiB` RSS, `15/16`, `74–85 t/s` без drafter). Для ежедневной агентской работы в `pi` в дефолтном `temp=0.0` уступает `Qwen4-35B-A3B` из-за спешки и повторов (`17` errs vs `2–3`); в плане — проверить `temp=0.6–1.0`, `reasoning_effort=high` и короткую подсказку в системном промпте.
