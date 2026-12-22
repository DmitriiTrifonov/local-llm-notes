---
title: "Inkling-2-Mini (GGUF IQ4_NL)"
date: 2026-12-22
family: "Inkling 2"
params: "26.4B total / 3.4B active (Looped MoE)"
quant: "IQ4_NL"
engine: "llama.cpp 1.2.0"
context_length: "32K tested"
source: "ggml-org/Inkling-2-Mini-GGUF"
tags: [model, inkling2, looped-moe, gguf, llama-cpp]
---

# Inkling-2-Mini

## Кратко

- **Источник:** `ggml-org/Inkling-2-Mini-GGUF` (`Inkling-2-Mini-IQ4_NL.gguf`)
- **Формат / квантизация:** `IQ4_NL` (текстовый режим `--no-mmproj`)
- **Размер на диске / в памяти:** `17.6 GB` на диске; RSS `17.5 GiB` (старт) / `20.2 GiB` (после `standard` HTTP-бенчмарка), swap `≤ 0`
- **Назначение:** компактная reasoning/coding-модель (looped MoE от Thinking Machines Lab) с очень экономным числом шагов в агентском цикле

## Команда / конфиг запуска

```bash
INK_DIR="$HOME/.cache/huggingface/hub/models--ggml-org--Inkling-2-Mini-GGUF/snapshots/0bdc580634ceac4c4d921f452777bf44228de9af"
llama-server -m "$INK_DIR/Inkling-2-Mini-IQ4_NL.gguf" \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics
```

## Параметры сэмплинга (проверенные в прогоне)

- `temperature`: `0.0`
- `max_tokens`: `128` (HTTP API) / `4096` (`Eval Suite v1`)

## Впечатления

### Плюсы
- **Лучшее качество среди трёх новых моделей пула:** **`14/16 (87.5%)`** на `Eval Suite v1` (`coding 5/6`, `ifeval 4/4`, `math_logic 3/4`, `extraction 2/2`) — оба провала (`code_expr_eval`, `math_combinatorics`) вызваны обрезкой `finish=length` на `4096` tok, **неверных ответов 0**.
- **Самый экономный агент в `Agent Suite v1` (`pi`):** **`6/6 (100.0%)`**, **всего `36` turns и `32` tool calls** (рекорд по лаконичности!), `2` tool errors, `swap_d ≤ 0`.
- **Компактный RSS:** `17.5–20.2 GiB` на `32K` (`q8_0` KV).

### Минусы / ограничения
- **Критическая деградация скорости на длинном контексте в `llama.cpp 1.2.0`:**
  - `short (525 tok)`: `eff_pp = 214.7 t/s`, `tg = 19.74 t/s`
  - `medium (3.9K tok)`: `eff_pp = 102.9 t/s`, `tg = 13.68 t/s`
  - `long (15.3K tok)`: **`eff_pp = 60.07 t/s` (`TTFT = 254.6s`!)**, `tg = 8.02 t/s`
  (Prefix cache спасает: `249.2s → 1.65s`, **`151.1×`**.)
- **Очень долгий wall-clock в `Agent Suite v1` (`pi`):** **`802.06s`** (в `6.5×` медленнее `llama-server + Qwen4-35B-A3B`); `implement_from_spec` завершилась ровно на отметке `240.01s`.

## Где хорошо себя показала

- Короткие/средние контексты (`≤ 4K`) и задачи, где важнее точность и минимальное число шагов, а не скорость prefill.

## Ссылки

- Отчёт по пулу: [`benchmarks/2026-12-22-model-pool-gemma4-and-inkling2.md`](../benchmarks/2026-12-22-model-pool-gemma4-and-inkling2.md)
- Артефакты: [`benchmarks/artifacts/2026-12-22-model-pool/inkling-2-mini-iq4nl/`](../benchmarks/artifacts/2026-12-22-model-pool/inkling-2-mini-iq4nl/)
- Инструкция воспроизведения: [`benchmarks/artifacts/2026-12-22-model-pool/reproduce.md`](../benchmarks/artifacts/2026-12-22-model-pool/reproduce.md)
