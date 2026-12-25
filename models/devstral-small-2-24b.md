---
title: "Devstral Small 2 24B (UD-Q4_K_XL)"
params: "23.57B (dense, Mistral 3)"
quant: "UD-Q4_K_XL (13.50 GiB)"
engine: "llama.cpp 1.2.0"
tags: [model, dense, mistral3, devstral, coding, agents]
---

# `Devstral Small 2 24B` (`UD-Q4_K_XL`)

- **Репозиторий:** `unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF` (`UD-Q4_K_XL`, `13.50 GiB`, Apache 2.0)
- **Архитектура:** dense `23.57B` (`mistral3`), без drafter.
- **Отчёт:** [benchmarks/2026-12-25-devstral-small-2-24b-q4.md](../benchmarks/2026-12-25-devstral-small-2-24b-q4.md)

## Результаты на Apple M5 Pro (48 GB, `-c 65536 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj`)

- **Память:** `19.0–23.2 GiB` RSS, `swap_d ≤ 0 MB`.
- **Скорость (`llama-bench`):** `pp512 = 471.5 t/s`, `pp4096 = 450.3 t/s`, `tg128 = 18.9 t/s` (`16.3 t/s` @ `16K`).
- **HTTP API:** `18.3 t/s` short, `17.7 t/s` @ `4K`, `15.8 t/s` @ `16K` (`TTFT 49.6s`, warm `395.5 ms` = `125.8×`).
- **`Eval Suite v1`:** **`11 / 16 (68.8%)`** (`coding 5/6`, `ifeval 3/4`, `math_logic 2/4`, `extraction 1/2`).
- **`Agent Suite v1 (pi)`:** **`6 / 6 (100%)`** за **`504.40s`**, `1` таймаут (`implement_from_spec`), `64` хода / `72` tools / `12` errs, всего `6 928` out tok.

## Вердикт

Лаконичная и предсказуемая в `pi`, но без drafter заметно медленнее и слабее по `Eval Suite v1` (`11/16`), чем `Qwen4-35B-A3B` и `gpt-oss-20b MXFP4` (`15/16`). Для M5 Pro 48 GB не приоритетна — можно смело удалить при освобождении диска.
