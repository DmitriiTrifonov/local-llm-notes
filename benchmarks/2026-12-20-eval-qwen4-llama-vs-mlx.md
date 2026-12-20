---
title: "Оценка качества (Eval Suite v1): Qwen4-35B-A3B — UD-Q4_K_XL (llama.cpp) vs 4bit-text (MLX)"
date: 2026-12-20
hardware: "Apple M5 Pro 48GB"
engine: "llama-server 1.2.0 vs mlx_lm.server PR #2140 (mlx 0.33.0)"
tags: [benchmark, evals, quality, llama-cpp, mlx, qwen4, coding, ifeval]
---

# Замер качества: `UD-Q4_K_XL` (`llama.cpp`) vs `4bit-text` (`MLX`) на `Qwen4-35B-A3B`

Проверка, теряет ли более лёгкий и быстрый MLX-квант (`4bit-text`, uniform affine 4-bit g64, `4.5 bpw`) в практическом качестве против динамического GGUF-кванта (`UD-Q4_K_XL`, `~4.9 bpw`). Замер выполнен единым офлайн-раннером [eval-quality-suite.py](../configs/eval-quality-suite.py) по набору [eval-suite-v1.md](../prompts/eval-suite-v1.md) (16 автопроверяемых задач).

> [!NOTE]
> Как и в замере скорости ([2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md](./2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md)), `mlx_lm.server` запускался из ветки PR [`ml-explore/mlx-lm#2140`](https://github.com/ml-explore/mlx-lm/pull/2140) (`0.32.3.dev33+g27402086c`). Повторная валидация после выхода стабильного релиза `mlx-lm` запланирована в [RESEARCH.md](../RESEARCH.md).

## Окружение

- **Железо:** [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md), от сети (`AC Power`, 100%)
- **Стек 1 ([llama.cpp](../engines/llama-cpp.md)):** `llama-server 1.2.0`, `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (`-ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --offline`)
- **Стек 2 ([MLX / mlx-lm](../engines/mlx-lm.md)):** `mlx_lm.server 0.32.3.dev33+g27402086c` (`mlx 0.33.0`), `mlx-community/Qwen4-35B-A3B-4bit-text` (`--prompt-cache-size 4`, `HF_HUB_OFFLINE=1`)
- **Параметры оценки:** `temperature = 0.0`, `max_tokens = 4096`, `disable_thinking = False`, строго `127.0.0.1:8080`, суммарно `2 954` входных токена на оба прогона (идентичная токенизация).

---

## Сводка по категориям

| Категория | `llama-server` (`UD-Q4_K_XL`) | `mlx_lm.server` (`4bit-text`) | Паритет |
| --- | ---: | ---: | :---: |
| `coding` (Python unit-тесты + SQLite) | **6 / 6 (100%)** | **6 / 6 (100%)** | Равно |
| `ifeval` (JSON, русский формат, CSV, tool-call) | **4 / 4 (100%)** | **4 / 4 (100%)** | Равно |
| `math_logic` (комбинаторика, Байес, логика, trace) | **3 / 4 (75%)** | **3 / 4 (75%)** | Равно |
| `extraction` (русское ТЗ, diff конфигов) | **2 / 2 (100%)** | **2 / 2 (100%)** | Равно |
| **ИТОГО** | **15 / 16 (93.8%)** | **15 / 16 (93.8%)** | **Полный паритет** |
| Суммарное время 16 запросов | `262.60 s` (`4m 28s` wall) | **`210.47 s`** (`3m 36s` wall) | `MLX` быстрее на **19.9%** |
| Всего выходных токенов / ср. скорость | `14 320` tok / `54.53 t/s` | `12 565` tok / **`59.70 t/s`** | `MLX` быстрее на **+9.5%** |

---

## Детализация задача-к-задаче

| Задача | Категория | `UD-Q4_K_XL` (статус / время / tok) | `MLX 4bit-text` (статус / время / tok) | Заметки |
| --- | --- | --- | --- | --- |
| `code_lru_cache` | `coding` | **PASS** (`24.67s` / `1373`) | **PASS** (`19.36s` / `1099`) | Все 8 unit-тестов + stress 500 ops |
| `code_merge_intervals` | `coding` | **PASS** (`17.25s` / `964`) | **PASS** (`11.70s` / `768`) | Граничные случаи + касающиеся интервалы |
| `code_expr_eval` | `coding` | **PASS** (`43.30s` / `2369`) | **PASS** (`13.47s` / `915`) | Рекурсивный спуск без `eval`, унарный `--` |
| `code_topo_sort` | `coding` | **PASS** (`12.04s` / `649`) | **PASS** (`7.94s` / `519`) | Лексикографический Кан + циклы + дубли |
| `code_bugfix_billing` | `coding` | **PASS** (`19.22s` / `1072`) | **PASS** (`10.80s` / `718`) | Иммутабельность + `Decimal` `ROUND_HALF_UP` |
| `code_sql_analytics` | `coding` | **PASS** (`7.98s` / `429`) | **PASS** (`8.29s` / `509`) | Живое выполнение SQL в `sqlite3` (window fn) |
| `ifeval_strict_json` | `ifeval` | **PASS** (`4.15s` / `215`) | **PASS** (`3.76s` / `223`) | Raw JSON без ` ``` `, сумма RAM = 192 |
| `ifeval_russian_constraints` | `ifeval` | **PASS** (`17.20s` / `955`, **81 слово**) | **PASS** (`21.71s` / `1179`, **89 слов**) | Оба прошли валидатор (`45..95`), `UD-Q4_K_XL` точнее уложился в целевые `50..85` |
| `ifeval_csv_transform` | `ifeval` | **PASS** (`3.78s` / `194`) | **PASS** (`3.65s` / `202`) | Raw CSV с сортировкой и расчётом `total` |
| `ifeval_tool_call` | `ifeval` | **PASS** (`1.52s` / `68`) | **PASS** (`2.74s` / `112`) | Русский запрос → точный JSON tool call |
| `math_combinatorics` | `math_logic` | **FAIL** (`74.59s` / `4096`, `length`) | **FAIL** (`71.91s` / `4096`, `length`) | Оба ушли в длинный перебор в `<think>` и упёрлись в `max_tokens=4096` |
| `math_bayes` | `math_logic` | **PASS** (`9.89s` / `548`) | **PASS** (`9.22s` / `576`) | Точная несократимая дробь `96/341` |
| `logic_constraints` | `math_logic` | **PASS** (`5.34s` / `267`) | **PASS** (`6.34s` / `388`) | Русская логическая сетка 4×4 |
| `logic_code_trace` | `math_logic` | **PASS** (`12.47s` / `661`) | **PASS** (`11.96s` / `788`) | Точный трейс замыканий и срезов `[12, 13, 14, 99]` |
| `extract_ru_spec` | `extraction` | **PASS** (`2.70s` / `127`) | **PASS** (`2.31s` / `134`) | 5/5 фактов без путаницы с устаревшими значениями |
| `extract_config_diff` | `extraction` | **PASS** (`6.50s` / `333`) | **PASS** (`5.31s` / `339`) | Точные `changed`, `added_in_b`, `removed_in_b` |

### Сырые артефакты

- **`llama-server` (`UD-Q4_K_XL`):** [eval-results.json](./artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/llama-cpp/eval-results.json), [eval-runs.jsonl](./artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/llama-cpp/eval-runs.jsonl), [eval-summary.md](./artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/llama-cpp/eval-summary.md)
- **`mlx_lm.server` (`4bit-text`):** [eval-results.json](./artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/mlx-lm/eval-results.json), [eval-runs.jsonl](./artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/mlx-lm/eval-runs.jsonl), [eval-summary.md](./artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/mlx-lm/eval-summary.md)

---

## Команда замера

```bash
python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "<engine-and-model>" \
  --max-tokens 4096 \
  --temperature 0.0 \
  --out-dir benchmarks/artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/<engine>
```

## Выводы

- **Качество `MLX 4bit-text` (`4.5 bpw`) не уступает `UD-Q4_K_XL` (`~4.9 bpw`)** на практическом наборе: **15/16 (93.8%)** у обоих, **100%** в кодинге (6/6), IFEval (4/4) и извлечении фактов (2/2). Единственное микроотличие — в `ifeval_russian_constraints` `UD-Q4_K_XL` точнее попал в целевую вилку слов (`81` при цели `50..85`, у `MLX` — `89` слов, что прошло мягкий допуск `45..95`).
- **`Qwen4-35B-A3B` очень сильна в кодинге, SQL, tool-calling и русском языке** — ни одной ошибки логики, синтаксиса или следования JSON/CSV-схемам на 15 пройденных задачах.
- **Типичная особенность thinking-режима `Qwen4`:** на задачах с ручным комбинаторным перебором (`math_combinatorics`) обе версии застревают в длинном рассуждении (`4096` токенов, `finish=length`) вместо вывода компактной формулы — для интерактивного чата и агентских вызовов полезно знать о `--chat-template-args '{"reasoning_effort": "low"}'` / `enable_thinking: false` либо достаточном `max_tokens`.
- **Практический итог:** для повседневной работы на Apple M5 Pro 48 GB `Qwen4-35B-A3B` в `MLX 4bit-text` даёт то же практическое качество при на ~20% более быстром сквозном прохождении задач (и 1.6–2.0x более быстром prefill), а `llama.cpp` (`UD-Q4_K_XL`, `q8_0 KV`) остаётся стабильным релизным эталоном без PR-зависимостей и с меньшим RSS.
