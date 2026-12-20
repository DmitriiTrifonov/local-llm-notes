---
title: "HTTP API Baseline: llama-server 1.2.0 на Qwen4-35B-A3B (UD-Q4_K_XL)"
date: 2026-12-20
hardware: "Apple M5 Pro 48GB"
engine: "llama.cpp 1.2.0 (llama-server, build 13368, commit 7b923e60a)"
tags: [benchmark, http-api, llama-cpp, prefix-cache, ttft, metal, qwen4, moe]
---

# Замер: HTTP API Baseline (`llama-server` + `bench-http-api.py`)

Первый сквозной (end-to-end) замер OpenAI-compatible HTTP API (`/v1/chat/completions`, SSE streaming) единым офлайн-скриптом [bench-http-api.py](../configs/bench-http-api.py). Этот же скрипт и набор сценариев (`standard`) будут использоваться для прямого сравнения с `mlx_lm.server` и другими серверами.

## Окружение

- **Железо:** [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md) (`MTLGPUFamilyMetal4`, `recommendedMaxWorkingSetSize = 40200.90 MB`)
- **ОС:** macOS 26.6 (Build `25G72`)
- **Питание:** от сети (`AC Power`, батарея 100%)
- **Движок и версия:** [llama.cpp](../engines/llama-cpp.md) `1.2.0` (`llama-server`, build `13368`, commit `7b923e60a`)
- **Модель:** `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (`33.74 GiB` в памяти)
- **Флаги сервера:** `--offline --host 127.0.0.1 --port 8080 -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics`
- **Параметры клиента:** `--suite standard --runs 3 --max-tokens 128 --temperature 0.0` (дефолтный режим модели — thinking / `reasoning_content`)
- **Время старта сервера:** `3s` до `/health = 200`
- **RSS процесса `llama-server` (до / после):** `24 301.2 MiB` / `27 436.6 MiB`
- **Swap (до / после):** `used = 2003.94M` → `used = 1939.94M` (нового свопа за прогон `0 MB`)
- **Проверка сети (`lsof -a -i -P -n -p <PID>`):** единственный сокет — `TCP 127.0.0.1:8080 (LISTEN)`, **0 внешних соединений** ([server-lsof.txt](./artifacts/2026-12-20-llama-server-http-api-baseline/server-lsof.txt)).

---

## Результаты

| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `short_cold_~512t` | cold | 3 | `576` | `128` | `572.6 ± 4.5` | `1006.04 ± 7.96` | `53.44 ± 0.23` | `18.7 ± 0.1` | `992.93 ± 7.85` | `53.45 ± 0.23` | `13` |
| `medium_cold_~4k` | cold | 3 | `4124` | `128` | `4090.6 ± 7.7` | `1008.16 ± 1.90` | `52.57 ± 0.24` | `19.0 ± 0.1` | `1006.94 ± 1.93` | `52.56 ± 0.24` | `13` |
| `long_cold_~16k` | cold | 2 | `16188` | `128` | `16852.2 ± 266.2` | `960.71 ± 15.17` | `52.38 ± 1.70` | `19.1 ± 0.6` | `960.80 ± 15.56` | `52.38 ± 1.70` | `13` |
| `prefix_cache_~16k` | cold | 1 | `16150` | `128` | `16477.1` | `980.15` | `53.18` | `18.8` | `980.55` | `53.18` | `13` |
| `prefix_cache_~16k` | **warm** | 3 | `16152` | `128` | **`173.1 ± 17.5`** | **`93905.84 ± 9124.14`** | `52.47 ± 0.37` | `19.1 ± 0.1` | `212.36 ± 28.51` | `52.46 ± 0.37` | **`16116`** |

- **Ускорение от Prefix Cache (`~16K` общий системный/документный префикс):** `TTFT` упал с **`16 477.1 ms` (16.5 с)** до **`173.1 ms` (0.17 с)** — ускорение в **95.17x** (переиспользовано `16 116` из `16 152` токенов, **99.8% cache hit**).
- **Суммарно по `/metrics`:** обработано `65 446` новых токенов промпта + `48 481` переиспользовано из KV-кэша; средний серверный `predicted_tokens_seconds` за всю сессию — `52.5 t/s` ([server-metrics.txt](./artifacts/2026-12-20-llama-server-http-api-baseline/server-metrics.txt)).

### Сырые артефакты

- Итоговый JSON: [http-bench-results.json](./artifacts/2026-12-20-llama-server-http-api-baseline/http-bench-results.json)
- Построчный JSONL всех запросов: [http-bench-runs.jsonl](./artifacts/2026-12-20-llama-server-http-api-baseline/http-bench-runs.jsonl)
- Авто-сводка Markdown: [http-bench-summary.md](./artifacts/2026-12-20-llama-server-http-api-baseline/http-bench-summary.md)
- Prometheus `/metrics` (до/после): [server-metrics.txt](./artifacts/2026-12-20-llama-server-http-api-baseline/server-metrics.txt)
- Проверка сокетов (`lsof -a`): [server-lsof.txt](./artifacts/2026-12-20-llama-server-http-api-baseline/server-lsof.txt)
- Вывод сервера: [llama-server-output.txt](./artifacts/2026-12-20-llama-server-http-api-baseline/llama-server-output.txt)

---

## Команда замера

```bash
# 1. Запуск llama-server в офлайн-режиме на 127.0.0.1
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

# 2. Прогон единого HTTP-бенчмарка
python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server 1.2.0 (q8_0 KV, -c 32768, -np 1, --no-mmproj)" \
  --suite standard \
  --runs 3 \
  --max-tokens 128 \
  --temperature 0.0 \
  --server-pid <PID> \
  --out-dir benchmarks/artifacts/2026-12-20-llama-server-http-api-baseline
```

## Выводы

- **Нулевой оверхед HTTP/SSE-слоя:** клиентский `tg t/s` совпал с внутренним серверным таймером `llama-server` с точностью до `0.01 t/s` (`52.4–53.4 t/s`, `ITL = 18.7–19.1 ms/токен`), а скорость на `16K` почти не отличается от `llama-bench` (`~54 t/s`).
- **Мощнейший эффект Prefix Cache:** для агентских/кодинговых сессий с длинным системным промптом и контекстом репозитория (~16K токенов) повторные ходы стартуют за **`173 ms`** вместо `16.5 s` (**95x ускорение**). Это будет ключевой метрикой при сравнении с `mlx_lm.server`.
- **Учёт thinking-моделей:** `Qwen4-35B-A3B` по умолчанию отдаёт первые токены в `delta.reasoning_content`, а не в `delta.content`. Скрипт [bench-http-api.py](../configs/bench-http-api.py) корректно отслеживает оба поля (плюс поддерживает `--disable-thinking` при необходимости).
- **Чистый офлайн подтверждён инструментально:** по `lsof -a` у `llama-server` не открывалось ни одного внешнего сетевого соединения.
