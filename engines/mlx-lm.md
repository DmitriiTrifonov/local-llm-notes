---
tool: "mlx-lm"
version: "0.32.3.dev33+g27402086c (PR #2140) / mlx 0.33.0"
os: "macOS 26.6"
date: 2026-12-20
tags: [engine, setup, mlx, mlx-lm, metal]
---

# MLX (`mlx-lm`)

Нативный open-source фреймворк Apple для запуска LLM на Apple Silicon (Unified Memory + Metal 4). Тестируется на [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md).

> [!IMPORTANT]
> На момент замера `2026-12-20` стабильный PyPI-релиз `mlx-lm 0.32.2` ещё не содержит архитектуру `qwen4_moe`. Для тестирования `Qwen4-35B-A3B` в изолированное окружение установлена ветка официального PR [`ml-explore/mlx-lm#2140`](https://github.com/ml-explore/mlx-lm/pull/2140) (коммит `27402086c3bb87b3cdcf0a1a88ea14c33b017854`, версия `0.32.3.dev33+g27402086c`). После слияния PR и выхода стабильного релиза `mlx-lm` требуется обновить окружение и повторить замеры.

## Установка и обновление

Изолированное окружение вынесено за пределы репозитория в `~/.venvs/mlx-lm` (Python `3.12.16`), установка и работа с HF идут с отключённой телеметрией:

```bash
mkdir -p ~/.venvs
/opt/homebrew/bin/python3.12 -m venv ~/.venvs/mlx-lm

# Базовая установка стабильного mlx + mlx-lm (нативный wheel macosx_26_0_arm64)
HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/pip install --upgrade pip mlx-lm

# Временно (до выхода стабильного релиза с поддержкой qwen4_moe): ветка PR #2140
HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/pip install --no-deps --force-reinstall \
  "git+https://github.com/ml-explore/mlx-lm.git@27402086c3bb87b3cdcf0a1a88ea14c33b017854"

# Проверка версий и Metal-устройства
~/.venvs/mlx-lm/bin/python -c \
  "import mlx.core as mx, mlx_lm; print('mlx:', mx.__version__, 'mlx_lm:', mlx_lm.__version__, mx.device_info())"
```

Когда `qwen4_moe` войдёт в стабильный релиз PyPI, откатить временную ветку на релиз:

```bash
HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/pip install --upgrade --force-reinstall --no-deps mlx-lm
```

## Скачивание весов и строгий офлайн-запуск

```bash
# 1. Одноразовое скачивание текстовой 4-bit модели (без trust_remote_code, ~31.2 GB)
HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/hf download mlx-community/Qwen4-35B-A3B-4bit-text

# 2. Микро-бенчмарк строго в офлайне
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/mlx_lm.benchmark \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  -p 16384 -g 128 -n 3

# 3. Локальный OpenAI-compatible HTTP-сервер строго в офлайне на 127.0.0.1
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/mlx_lm.server \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --host 127.0.0.1 \
  --port 8080 \
  --prompt-cache-size 4 \
  --log-level INFO
```

### Полезные флаги `mlx_lm.server`

- `--host 127.0.0.1 --port 8080` — привязка строго к loopback.
- `--prompt-cache-size N` / `--prompt-cache-bytes BYTES` — ограничение встроенного мульти-сессионного кэша промптов (по умолчанию сервер держит до ~10 последовательностей, что на `16K` может доедать +3–4 GB RAM).
- `--kv-bits 8` / `--kv-bits 4` (`--kv-group-size 64`, `--quantized-kv-start 5000`) — квантизация KV-кэша для очень длинных контекстов (включает одиночный режим без батчинга).
- `--chat-template-args '{"enable_thinking":false}'` — отключение thinking-режима на уровне шаблона (для `Qwen4`).

## Конфигурация

- **Окружение:** `~/.venvs/mlx-lm` (`mlx 0.33.0`, `mlx-metal 0.33.0`, `transformers 5.27.1`, `huggingface-hub 2.8.0`, `hf-xet 1.8.2`).
- **Кэш моделей:** общий с `llama.cpp` — `~/.cache/huggingface/hub/`.
- **Обязательные переменные окружения:**
  - `HF_HUB_DISABLE_TELEMETRY=1` — всегда (при установке и скачивании).
  - `HF_HUB_OFFLINE=1` — всегда при инференсе и запуске сервера.
- **Проверка отсутствия внешних соединений:** `lsof -a -i -P -n -p <PID>` подтвердила единственный сокет `TCP 127.0.0.1:8080 (LISTEN)` ([server-lsof.txt](../benchmarks/artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/server-lsof.txt)).

## Типичные проблемы и решения (Troubleshooting)

- **Проблема:** `Model type qwen4_moe not supported` в стабильном `mlx-lm 0.32.2`.
  - **Решение:** временно использовать PR `#2140` (`git+https://github.com/ml-explore/mlx-lm.git@27402086c3bb87b3cdcf0a1a88ea14c33b017854`) до выхода официального релиза.
- **Проблема:** модель требует `--trust-remote-code` (например, `Qwen4-35B-A3B-oQ4e-mtp`).
  - **Решение:** предпочитать текстовые конвертации со стандартным HF tokenizer + Jinja (`mlx-community/Qwen4-35B-A3B-4bit-text`), чтобы не исполнять сторонний Python-код из репозитория модели.
- **Проблема:** рост RSS `mlx_lm.server` при серии разных длинных промптов.
  - **Решение:** ограничивать встроенный prompt cache через `--prompt-cache-size` или `--prompt-cache-bytes` (по умолчанию сервер кэширует несколько предыдущих диалогов в памяти).
- **Проблема:** у `mlx_lm.server` нет эндпоинта `/health` и `/metrics` (возвращают `404`).
  - **Решение:** для проверки готовности использовать `GET /v1/models`, а замер `TTFT`/`tg`/`ITL` снимать клиентом [bench-http-api.py](../configs/bench-http-api.py).

## Ссылки

- Сравнительный замер `llama.cpp` vs `MLX`: [2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md](../benchmarks/2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md)
- Профиль железа: [macbook-pro-m5-pro-48gb.md](../hardware/macbook-pro-m5-pro-48gb.md)
- Репозиторий: https://github.com/ml-explore/mlx-lm
- PR поддержки Qwen4 MoE: https://github.com/ml-explore/mlx-lm/pull/2140
