---
title: "Qwen4-35B-A3B"
date: 2026-12-20
family: "Qwen4"
params: "35B MoE (3B active) + 20B N-gram embedding (~56.4B total)"
quant: "UD-Q4_K_XL (GGUF) / 4bit-text (MLX)"
engine: "llama.cpp 1.2.0 / mlx-lm (PR #2140)"
context_length: "1 048 576 native (32K–128K практично на 48 GB)"
source: "unsloth/Qwen4-35B-A3B-GGUF | mlx-community/Qwen4-35B-A3B-4bit-text"
tags: [model, qwen4, moe, hybrid, coding, reasoning, russian]
---

# Qwen4-35B-A3B

Гибридная MoE-модель (35B параметров / 3B активных + 20B таблица N-gram эмбеддингов): 30 рекуррентных слоёв (`Gated DeltaNet`, фиксированный state `63 MiB`) + 10 слоёв внимания (`Qwen Sparse Attention`, каждый 4-й слой). Основная эталонная модель текущего исследования на [Apple M5 Pro 48 GB](../hardware/macbook-pro-m5-pro-48gb.md).

## Кратко

- **Источники (Hugging Face):**
  - GGUF: `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (`33.74 GiB` в памяти, ~4.9 bpw; в репо также есть `mmproj-BF16.gguf` на `861 MiB`, отключается через `--no-mmproj`)
  - MLX: `mlx-community/Qwen4-35B-A3B-4bit-text` (`~31.2 GB` / `~29.1 GiB`, 4-bit affine g64, 4.5 bpw, чистый текст без vision/MTP и без `trust_remote_code`)
- **Нативный контекст:** `1 048 576` (1M токенов). **Критично:** в `llama.cpp` всегда задавать `-c` явно (`32768`, `65536` или `131072`), иначе `-c 0` пытается выделить ~25.6 GiB под 1M KV-кэш и вызывает Metal OOM.
- **Назначение:** локальный кодинг, SQL, tool-calling, разбор длинных документов/логов, рассуждения, работа с русским языком.

## Команды запуска (строго офлайн, `127.0.0.1`)

### Вариант 1: `llama-server` (стабильный релиз `1.2.0`, компактная память + `/metrics`)

```bash
llama-server \
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
  --offline \
  --host 127.0.0.1 \
  --port 8080 \
  -ngl 99 \
  -c 32768 \
  -np 1 \
  -fa on \
  -ctk q8_0 -ctv q8_0 \
  --no-mmproj \
  --metrics
```

*Благодаря гибридной архитектуре с `-ctk q8_0 -ctv q8_0` контекст на `32K` весит всего `493 MiB`, на `64K` — `918 MiB`, на `128K` — `1 768 MiB`.*

### Вариант 2: `mlx_lm.server` (максимальная скорость, пока PR `#2140` до релиза PyPI)

```bash
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/mlx_lm.server \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --host 127.0.0.1 \
  --port 8080 \
  --prompt-cache-size 4 \
  --log-level INFO
```

## Параметры сэмплинга и thinking-режим

- Для детерминированного кодинга, извлечения фактов и eval: `temperature = 0.0`.
- По умолчанию модель отвечает в **thinking-режиме** (`delta.reasoning_content` → затем `delta.content`), поэтому для сложных задач закладывать `max_tokens >= 2048–4096`.
- Для быстрого не-thinking ответа: `chat_template_kwargs: {"enable_thinking": false}` (или `{"reasoning_effort": "low"}`).

## Впечатления и результаты замеров

### Плюсы
- **Отличная скорость на M5 Pro 48 GB:**
  - `llama.cpp` (`q8_0 KV`): `pp ~920–1180 t/s`, `tg ~52.4–54.7 t/s` стабильно до `32K`, warm prefix cache `16K` — `173 ms` (`95x`).
  - `MLX` (`4bit-text`, PR `#2140`): `pp ~1824–1997 t/s` (**1.6–2.0x быстрее**), `tg ~55–63 t/s`, warm prefix cache `16K` — `154 ms`.
- **Высокое качество (15/16 = 93.8% на [Eval Suite v1](../prompts/eval-suite-v1.md)):** `6/6` в кодинге (включая рекурсивный парсер, Кан, bugfix с `Decimal`, SQLite window functions), `4/4` IFEval (включая русский и tool-call), `2/2` извлечение/diff.
- **100% удержание контекста на 31K (18/18 PASS):** и на `f16`, и на `q8_0`, и на `q4_0` KV-кэше, включая усложнённый архив с 600 уникальными отвлекающими записями.
- **Крошечный KV-кэш** благодаря гибридной архитектуре (30 рекуррентных + 10 attention слоёв).

### Минусы / ограничения
- **Крупные веса (~31–34 GiB):** занимают большую часть `MTL0` (`37.4 GiB`), оставляя немного запаса под другие GPU-приложения.
- **Риск overthinking в `<think>`:** на задачах, провоцирующих ручной перебор (например, `math_combinatorics`), может потратить весь бюджет `max_tokens=4096` на рассуждения и не выдать финальный ответ.
- **Поддержка в `mlx-lm` пока в PR `#2140`:** до выхода стабильного PyPI-релиза `mlx-lm` требуется dev-ветка (`0.32.3.dev33+g27402086c`).

## Где хорошо себя показала

- Повседневный локальный кодинг (Python, SQL, рефакторинг и поиск багов).
- Агентские и IDE-сессии с длинным общим контекстом (`16K–32K+`) за счёт быстрого prefix cache (`154–173 ms`).
- Строгие структурированные форматы (raw JSON, CSV, tool-calling) и работа с техническим русским языком.

## Ссылки

- Baseline `llama-bench`: [2026-12-20-llama-cpp-qwen4-35b-a3b-baseline.md](../benchmarks/2026-12-20-llama-cpp-qwen4-35b-a3b-baseline.md)
- Тюнинг `32K`, KV-кэш и 31K Passkey/NIAH: [2026-12-20-llama-cpp-kv-cache-and-passkey.md](../benchmarks/2026-12-20-llama-cpp-kv-cache-and-passkey.md)
- HTTP API Baseline (`llama-server`): [2026-12-20-llama-server-http-api-baseline.md](../benchmarks/2026-12-20-llama-server-http-api-baseline.md)
- Сравнение скорости `llama.cpp` vs `MLX`: [2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md](../benchmarks/2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md)
- Оценка качества (`UD-Q4_K_XL` vs `MLX 4bit-text`): [2026-12-20-eval-qwen4-llama-vs-mlx.md](../benchmarks/2026-12-20-eval-qwen4-llama-vs-mlx.md)
