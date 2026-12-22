---
title: "Qwen3.6-35B-A3B (GGUF UD-Q4_K_XL)"
date: 2026-12-22
family: "Qwen3.6"
params: "35B total / 3B active (MoE)"
quant: "UD-Q4_K_XL"
engine: "llama.cpp 1.2.0"
context_length: "32K tested"
source: "unsloth/Qwen3.6-35B-A3B-GGUF"
tags: [model, qwen36, moe, gguf, llama-cpp]
---

# Qwen3.6-35B-A3B

## Кратко

- **Источник:** `unsloth/Qwen3.6-35B-A3B-GGUF` (`Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`)
- **Формат / квантизация:** `UD-Q4_K_XL` (текстовый режим `--no-mmproj`)
- **Размер на диске / в памяти:** `22.4 GB` на диске; RSS `21.7 GiB` (старт) / `23.9 GiB` (после `standard` HTTP-бенчмарка), swap `0.0 MB`
- **Назначение:** быстрая локальная MoE-модель; прямое сравнение поколения `Qwen3.6` vs `Qwen4-35B-A3B`

## Команда / конфиг запуска

```bash
Q36_DIR="$HOME/.cache/huggingface/hub/models--unsloth--Qwen3.6-35B-A3B-GGUF/snapshots/a483e9e6cbd595906af30beda3187c2663a1118c"
llama-server -m "$Q36_DIR/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf" \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics
```

## Параметры сэмплинга (проверенные в прогоне)

- `temperature`: `0.0`
- `max_tokens`: `128` (HTTP API) / `4096` (`Eval Suite v1`)

## Впечатления

### Плюсы
- **Очень высокая скорость на `llama-server 1.2.0`:**
  - `short (563 tok)`: `eff_pp = 1 265.1 t/s`, **`tg = 64.66 t/s`** (`ITL = 15.5 ms`)
  - `medium (4.1K)`: `eff_pp = 1 514.7 t/s`, `tg = 59.61 t/s`
  - `long (16.2K)`: **`eff_pp = 1 339.1 t/s`**, `tg = 52.30 t/s`
  - Prefix cache: `12.36s → 162.7 ms` (**`75.95×`**)
- **Компактнее `Qwen4-35B-A3B` в памяти:** RSS `21.7–23.9 GiB` (vs `27.4 GiB` у `Qwen4`), `0 MB` swap.

### Минусы / ограничения
- **Экстремальный overthinking при `max_tokens=4096`:** в `Eval Suite v1` набрала **`8/16 (50.0%)`**, причём **все 8 фейлов** — `finish=length` (`coding 2/6`, `ifeval 3/4`, `math_logic 1/4`, `extraction 2/2`).
- **Слабее `Qwen4-35B-A3B` в агентском цикле `pi`:** **`5/6 (83.3%)`** за **`262.80s`** (`54` turns, `70` tools, **`14` tool errors**, провалила `implement_from_spec` из-за бага в `_set_nested`) против **`6/6` за `123.86s`** у `Qwen4-35B-A3B`.

## Где хорошо себя показала

- Как наглядный ориентир, насколько сильно `Qwen4-35B-A3B` улучшила дисциплину reasoning и tool-calling относительно `Qwen3.6` при сопоставимых скоростях.

## Ссылки

- Отчёт по пулу: [`benchmarks/2026-12-22-model-pool-gemma4-and-inkling2.md`](../benchmarks/2026-12-22-model-pool-gemma4-and-inkling2.md)
- Артефакты: [`benchmarks/artifacts/2026-12-22-model-pool/qwen3.6-35b-a3b-ud-q4kxl/`](../benchmarks/artifacts/2026-12-22-model-pool/qwen3.6-35b-a3b-ud-q4kxl/)
- Инструкция воспроизведения: [`benchmarks/artifacts/2026-12-22-model-pool/reproduce.md`](../benchmarks/artifacts/2026-12-22-model-pool/reproduce.md)
