---
title: "Gemma 4 31B-it (GGUF UD-Q4_K_XL + MTP)"
date: 2026-12-22
family: "Gemma 4"
params: "31B (Dense)"
quant: "UD-Q4_K_XL"
engine: "llama.cpp 1.2.0"
context_length: "256K native (32K tested)"
source: "unsloth/gemma-4-31B-it-GGUF"
tags: [model, gemma4, dense, gguf, llama-cpp, mtp]
---

# Gemma 4 31B-it

## Кратко

- **Источник:** `unsloth/gemma-4-31B-it-GGUF` (`gemma-4-31B-it-UD-Q4_K_XL.gguf` + `mtp-gemma-4-31B-it.gguf`)
- **Формат / квантизация:** `UD-Q4_K_XL` (текстовый режим `--no-mmproj`) + drafter **MTP (`514.7 MB`)**
- **Размер на диске / в памяти:** `18.8 GB` + `0.51 GB` на диске; RSS `20.8 GiB` (старт) / `30.2 GiB` (после `standard` HTTP-бенчмарка)
- **Назначение:** плотная (dense) reasoning/coding-модель; прямое сравнение с MoE `Gemma 4 26B-A4B-it` и `Muse-Glimmer-1.5-30B`

## Команда / конфиг запуска

```bash
G31_DIR="$HOME/.cache/huggingface/hub/models--unsloth--gemma-4-31B-it-GGUF/snapshots/c1ac76e99d5513b141e8adde7288b85c3f9c32ec"
llama-server -m "$G31_DIR/gemma-4-31B-it-UD-Q4_K_XL.gguf" \
  --model-draft "$G31_DIR/mtp-gemma-4-31B-it.gguf" \
  --spec-type draft-mtp -ngld 999 \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics
```

## Параметры сэмплинга (проверенные в прогоне)

- `temperature`: `0.0`
- `max_tokens`: `128` (HTTP API) / `4096` (`Eval Suite v1`)

## Впечатления

### Плюсы
- **MTP (`--spec-type draft-mtp`, `514.7 MB`) работает из коробки и даёт `1.7–2.5×` ускорение:**
  - `short (592 tok)`: `11.88 → 29.29 t/s` (**2.47×**)
  - `medium (4.3K)`: `11.48 → 27.28 t/s` (**2.38×**)
  - `long (17K)`: `9.96 → 17.15 t/s` (**1.72×**)
  - Prefix cache: `66.10s → 863.2 ms` (**76.57×**).
- **Лаконичнее и точнее `26B-A4B` на `Eval Suite v1`:** **`13/16 (81.2%)`** (`coding 5/6`, `ifeval 4/4`, `math_logic 2/4`, `extraction 2/2`). Только 2 обрезки (`math_combinatorics`, `math_bayes`) + `code_expr_eval` использовала запрещённый `eval()`.
- **Очень чистый tool-calling в `Agent Suite v1` (`pi`):** **`6/6 (100.0%)`**, **`502.30s`**, `54` turns, `48` tools, **всего `1` tool error** (лучше, чем у `26B-A4B`: `5` errs).

### Минусы / ограничения
- **Без MTP слишком медленная для комфортной работы:** `9.96–11.88 t/s` (`eff_pp 207–263 t/s`) — на 11-й задаче `Eval Suite v1` упёрлась в 300-секундный HTTP-таймаут.
- **Высокий RSS и подкачка в агентском прогоне:** RSS после `standard` HTTP достиг `30.2 GiB`, а в ходе `Agent Suite v1` `vm.swapusage` вырос с `1.47G` до **`6.83G`** (вероятно, наложение на фоновое давление памяти ОС).
- **Медленный cold prefill:** `231–284 t/s` (~4–5× медленнее MoE `Gemma 4 26B-A4B-it`).

## Где хорошо себя показала

- Задачи, где важнее аккуратность рассуждений и чистота tool-calls, чем минимальная задержка (`Eval Suite v1` `13/16`, `Agent Suite v1` `6/6` с `1` ошибкой).
- **Обязательно запускать с MTP** (`--spec-type draft-mtp -ngld 999`).

## Ссылки

- Артефакты (без MTP): [`benchmarks/artifacts/2026-12-22-model-pool/gemma-4-31b-ud-q4kxl/`](../benchmarks/artifacts/2026-12-22-model-pool/gemma-4-31b-ud-q4kxl/)
- Артефакты (с MTP): [`benchmarks/artifacts/2026-12-22-model-pool/gemma-4-31b-ud-q4kxl-mtp/`](../benchmarks/artifacts/2026-12-22-model-pool/gemma-4-31b-ud-q4kxl-mtp/)
- Инструкция воспроизведения: [`benchmarks/artifacts/2026-12-22-model-pool/reproduce.md`](../benchmarks/artifacts/2026-12-22-model-pool/reproduce.md)
