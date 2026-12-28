---
title: "Локальные кодинг-агенты: pi и opencode на 127.0.0.1:8080"
date: 2026-12-22
tags: [workflow, agents, pi, opencode, offline, llama-cpp, strata, mlx]
---

# Подключение `pi` и `opencode` к локальному API (строго офлайн)

Практический гайд для [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md). Все серверы слушают только `127.0.0.1:8080`, работают с `HF_HUB_OFFLINE=1` и `HF_HUB_DISABLE_TELEMETRY=1` и проверены через `lsof -a`.

## 1. Какой сервер выбрать

| Сценарий | Команда запуска | Примечание |
| --- | --- | --- |
| **Дефолт на каждый день (максимум скорости + `128K`)** | `./configs/serve-strata-qwen4.sh 8080` | `Strata` (`Qwen4-35B-A3B`), `12/12` (`pi` + `opencode`), `0 MB` swap; `STRATA_CACHE_MESSAGE_BOUNDARY=1` уже включён |
| **Универсальный релизный стандарт (`llama.cpp`)** | `./configs/serve-llama-preset.sh qwen4 8080 65536` | `Qwen4-35B-A3B UD-Q4_K_XL`, `q8_0 KV`, `15/16`, **`123.86s`** в `pi`; `-c 65536` избегает раннего обрыва на `~90%` от `32K` |
| **Максимум дисциплины tool-calling** | `./configs/serve-llama-preset.sh muse-q6 8080 65536` | `Muse-Glimmer-1.5-30B UD-Q6_K_XL + DFlash-2`, **`0/102` tool errors** |
| **Самый быстрый и лёгкий MoE (`17–20 GiB` RSS)** | `./configs/serve-llama-preset.sh gemma4-26b-mtp 8080 65536` | `Gemma 4 26B-A4B-it + MTP`, до **`95–101 t/s`** (`short`), `6/6` в `pi` |
| **Dense с короткими рассуждениями** | `./configs/serve-llama-preset.sh gemma4-31b-mtp 8080 65536` | `Gemma 4 31B-it + MTP`, `13/16`, `1` tool error в `pi` |
| **Быстрый запуск MLX-модели без перепаковки** | `./configs/serve-mlx-qwen4.sh 8080 2` | Для `opencode` ограничивать `--prompt-cache-size` (`1–2`), иначе возможен swap |

## 2. Проверка, что сервер офлайн и готов

```bash
curl -s http://127.0.0.1:8080/health
curl -s http://127.0.0.1:8080/v1/models | head -c 400
lsof -nP -iTCP -sTCP:LISTEN -a -p "$(pgrep -f '127.0.0.1.*8080|llama-server|serve.server' | head -n 1)"
sysctl vm.swapusage
```

## 3. Подключение `pi` (`v1.11.0`) — рекомендуемый харнесс

*(Обновлено с `v1.5.2` 2026-12-24; прошлые замеры `Agent Suite v1` и первый прогон `ezh` выполнены на `v1.5.2`.)*

По замерам [Agent Suite v1](../benchmarks/2026-12-21-agent-benchmarks-opencode-pi.md) `pi` в **`3.0–5.1×` быстрее `opencode`** (стартовый промпт `~1.5K` vs `~9.3K` tok).

Пример изолированного запуска (подставить точный `id` из `/v1/models`):

```bash
# Через OpenAI-совместимый endpoint http://127.0.0.1:8080/v1
# В конфиге моделей pi задать:
#   baseUrl: "http://127.0.0.1:8080/v1"
#   apiKey:  "local"
#   api:     "openai-completions"
#   contextWindow: 65536   # должен точно совпадать с -c у llama-server (131072 для Strata 128K)
#
# Для переключения effort / thinking прямо из pi (1.11.0+) и ezh (/effort):
#   "reasoning": true,
#   "compat": {
#     "supportsReasoningEffort": true,
#     "thinkingFormat": "chat-template",
#     "chatTemplateKwargs": {
#       "enable_thinking": { "$var": "thinking.enabled" },
#       "reasoning_effort": { "$var": "thinking.effort", "omitWhenOff": true }
#     }
#   },
#   "thinkingLevelMap": {
#     "off": "off", "minimal": null, "low": "low",
#     "medium": null, "high": "high", "xhigh": "xhigh", "max": null
#   }
#
# Для Muse-Glimmer-1.5-30B (дефолт шаблона: xhigh=512; есть low=8, medium=32, high=256, xhigh=512):
#   "compat": {
#     "supportsReasoningEffort": true,
#     "thinkingFormat": "chat-template",
#     "chatTemplateKwargs": { "reasoning_effort": { "$var": "thinking.effort", "omitWhenOff": true } }
#   },
#   "thinkingLevelMap": {
#     "off": "low", "minimal": null, "low": "low",
#     "medium": "medium", "high": "high", "xhigh": "xhigh", "max": null
#   }
```

## 4. Подключение `opencode` (`v2.6.4`)

- Используйте `http://127.0.0.1:8080/v1` с любым фиктивным ключом (`local`) и `baseURL` локального сервера.
- Для `opencode` особенно критичен prefix cache:
  - **`Strata`:** обязательно `STRATA_CACHE_MESSAGE_BOUNDARY=1` (выставлено в `configs/serve-strata-qwen4.sh`).
  - **`MLX`:** избегать `--prompt-cache-size 4` (уходит в `+2.2 GB` swap); лучше `Strata` или `llama-server`.
  - **`llama-server`:** работает стабильно с `-ctk q8_0 -ctv q8_0 -np 1 -c 65536` (по умолчанию в `serve-llama-preset.sh`).

## 5. Управление `thinking` / `max_tokens`

- **Для быстрых ответов без длинных рассуждений** (на моделях с поддержкой шаблона): передавать `chat_template_kwargs: {"enable_thinking": false}` или `{"reasoning_effort": "low"}`.
- **Для `Gemma 4 26B-A4B-it`:** в дефолтном thinking-режиме выставляйте `max_tokens >= 8192`, иначе длинные рассуждения обрезаются на `4096`.
- **Если `pi` отвечает `Response was truncated before completion` на `llama-server` (`Qwen4-35B-A3B`, `-c 32768`):**
  - В логах `llama-server` (`1.2.0`, build `13368`) это проявляется как мгновенная остановка `eval time = 0.00 ms / 1 tokens` при `truncated = 0` и `f_keep = 1.000` на `n_tokens ≈ 29.0–29.5K` (**`88.6–90.0%` от `32768`**). При этом в `pi` процент может казаться заниженным (`~71%`), если `contextWindow` в `models.json` не совпадает с `-c` сервера.
  - **Фикс:** запускать с **`-c 65536`** (дефолт в `configs/serve-llama-preset.sh`) и выставить `"contextWindow": 65536` в `~/.pi/agent/models.json`. Для гибридной `Qwen4-35B-A3B` с `q8_0 KV` это всего **`+425 MiB`** (`493 → 918 MiB`); проверено до **`47 055` токенов** (`43.58 t/s`, `f_sim_best = 0.998`, `truncated = 0`).
  - Также учитывайте, что `llama-server` по умолчанию сохраняет историю рассуждений (`preserving reasoning`), поэтому в длинных агентских сессиях `32K` заполняется быстрее.
  - В `pi` для сброса залипшей сессии используйте **`/new`** (не `/clear` — он уходит модели как обычный текст); для переключения модели — `/model`.
- **Автоматическая проверка качества и агентских задач:**
  - `python3 configs/eval-quality-suite.py --base-url http://127.0.0.1:8080 --max-tokens 4096`
  - `python3 configs/bench-agent-suite.py --harness pi --backend local --base-url http://127.0.0.1:8080/v1 --timeout 240`

## Ссылки

- Сводка результатов: [SUMMARY.md](../SUMMARY.md)
- Агентские бенчмарки: [2026-12-21-agent-benchmarks-opencode-pi.md](../benchmarks/2026-12-21-agent-benchmarks-opencode-pi.md)
- Пул моделей: [2026-12-22-model-pool-gemma4-and-inkling2.md](../benchmarks/2026-12-22-model-pool-gemma4-and-inkling2.md)
