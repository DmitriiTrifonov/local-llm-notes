---
title: "Сводка исследования: локальные LLM на Apple M5 Pro (48 GB)"
date: 2026-12-20
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
tags: [summary, research, llama-cpp, mlx, strata, qwen4]
---

# Сводка исследования: локальные LLM на Apple M5 Pro (48 GB)

Единая итоговая сводка циклов 1 и 2 (`2026-12-20` – `2026-12-22`): подбор полностью приватного open-source стека (`llama.cpp`, `MLX`, `Strata`) и лучших моделей под **48 GB Unified Memory**.

- **Трекер, журнал решений и план следующих шагов:** [RESEARCH.md](./RESEARCH.md)
- **Профиль стенда:** [MacBook Pro (Apple M5 Pro, 48 GB)](./hardware/macbook-pro-m5-pro-48gb.md) — macOS 26.6 (`25G72`), `MTLGPUFamilyMetal4`, стоковый лимит `MTL0 = 38 338 MiB` (`40.2 GB`), `iogpu.wired_limit_mb = 0`, питание от сети (`AC Power`).
- **Принцип приватности (подтверждён через `lsof -a`):** только open-source движки без телеметрии и автообновлений, строгий офлайн (`--offline`, `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`), привязка строго к `127.0.0.1:8080`, **0 внешних сетевых соединений**.

---

## 0. Главный вердикт: что лучше всего прямо сейчас

| Сценарий | Лучшая связка | Почему это победитель |
| --- | --- | --- |
| **Дефолт на каждый день (агенты + кодинг)** | **`Qwen4-35B-A3B` (`UD-Q4_K_XL`) + `pi v1.5.2`** на **`Strata`** *(или `llama-server`)* | Лучший баланс всего: **`15/16`**, **`12/12` (`Strata`)**, **`123.86–137.24s`** в `pi`, `0 MB` swap, нет просадки на длинном контексте |
| **Максимум скорости и `64K–128K` контекст** | **`Qwen4-35B-A3B` (`UD-Q4_K_XL`) + `Strata 0.1.85-metal`** | Prefill **`1 855 t/s` @ 16K** / `1 760 t/s` @ 66K, decode **`64–72 t/s`**, **`9.1–11.4 GiB`** свободной Metal VRAM |
| **Минимум ошибок tool-calling (качество > скорость)** | **`Muse-Glimmer-1.5-30B` (`UD-Q6_K_XL` + `DFlash-2`) + `llama-server`** | **`15/16`** (`coding 6/6`) и **`12/12` с `0/102` tool errors** (`pi` + `opencode`), `0 MB` swap; но в `3.5–3.9×` медленнее `Qwen4` в `pi` |
| **Самый быстрый лёгкий MoE (`17–20 GiB` RSS)** | **`Gemma 4 26B-A4B-it` (`UD-Q4_K_XL` + `MTP`) + `llama-server`** | **`95.4 t/s` (`short`, пик `101 t/s`)**, **`1 575 t/s`** @ `4K`, `17.3–19.8 GiB` RSS, **`6/6`** в `pi` (`288.16s`), `0 MB` swap |
| **Запуск модели >48 GB (SSD-стриминг)** | **`Qwen3.8-Flash-Next Gyro-S` (`58.5 GB`) + `Strata` (`STRATA_METAL_STREAM=1`)** | **`31–35 t/s` decode**, `712 t/s` prefill @ `16K`, **`13/16`** (0 обрезок), **`6/6`** в `pi` (`452.73s`, `2` errs), **`0 MB` swap** |
| **Лучшая dense-модель с короткими рассуждениями** | **`Gemma 4 31B-it` (`UD-Q4_K_XL` + `MTP`) + `llama-server`** | MTP ускоряет в `1.7–2.5×`, **`13/16`**, **`6/6`** в `pi` (всего `1` err), но RSS до `30.2 GiB` |
| **Лучшая экономичность шагов (только короткий контекст)** | **`Inkling-2-Mini` (`IQ4_NL`) + `llama-server`** | **`14/16`** (0 неверных ответов) и рекордные **`36` turns / `32` tools** в `pi`, но на `15.3K` cold падает до **`60.1 t/s` (`TTFT = 254.6s`)** |
| **Не выбирать** | `Qwen3.6-35B-A3B` (`UD-Q4_K_XL`), `MLX + opencode` (`--prompt-cache-size 4`) | `Qwen3.6` быстрая (`64.7 t/s`), но тонет в overthinking (`8/16`) и ошибается в `pi` (`5/6`, `14` errs). `MLX + opencode` уходит в `+2.2 GB` swap и `3` таймаута |

### Единая сравнительная таблица (все модели и движки)

| Модель × Движок (квант / режим) | `Eval Suite v1` | `Agent pi` (6 задач) | `Agent opencode` (6 задач) | `15–17K` (`pp` / `tg`) | `Short` `tg` | RSS / Swap |
| --- | ---: | --- | --- | ---: | ---: | --- |
| **`Qwen4-35B-A3B` × `Strata`** (`UD-Q4_K_XL`, `int8 KV`, `ple-io direct`) | *н/д* | **`6/6`**, `137.24s` | **`6/6`**, **`409.40s`** | **`1 855`** / **`68.0 t/s`** | `60.4 t/s` | `30.2 GiB` / **`0 MB`** |
| **`Qwen4-35B-A3B` × `llama-server`** (`UD-Q4_K_XL`, `q8_0 KV`) | **`15/16 (93.8%)`** | **`6/6`**, **`123.86s`** | `5/6`–`6/6`* | `~960–1 010` / `52.4 t/s` | `53.4 t/s` | `27.4 GiB` / **`0 MB`** |
| **`Qwen4-35B-A3B` × `MLX`** (`4bit-text`, PR `#2140`) | **`15/16 (93.8%)`** | `5/6`, `262.04s` | `3` таймаута, `877.91s` | `~1 560` / `54.8 t/s` | **`61.7 t/s`** | `30.0 GiB` / **`+2.2 GB` (opencode)** |
| **`Muse-Glimmer-1.5-30B` × `llama-server`** (`UD-Q6_K_XL` + `DFlash-2`) | **`15/16 (93.8%)`** | **`6/6`**, `486.98s`, **`0` errs** | **`6/6`**, `1 021.89s`, **`0` errs** | — / `24.7 t/s` avg | пик `46.8 t/s` | `+2.2 GiB` drafter / **`0 MB`** |
| **`Gemma 4 26B-A4B-it` × `llama-server`** (`UD-Q4_K_XL` + `MTP`, `q8_0 KV`) | `10/16 (62.5%)`† | **`6/6`**, `288.16s`, `7` errs | *не прогон.* | `1 380` / `55–64 t/s` | **`95.4 t/s`** | **`17.3–19.8 GiB`** / **`0 MB`** |
| **`Gemma 4 26B-A4B-it` × `llama-server`** (`UD-Q4_K_XL`, без MTP) | `10/16 (62.5%)`† | **`6/6`**, `382.46s`, `5` errs | *не прогон.* | `1 195` / `42.3 t/s` | `53.9 t/s` | `16.9–19.5 GiB` / **`0 MB`** |
| **`Qwen3.8-Flash-Next Gyro-S` × `Strata`** (`58.5 GB`, `STRATA_METAL_STREAM=1`) | `13/16 (81.2%)` | **`6/6`**, `452.73s`, `2` errs | *не прогон.* | `712` / `33.4 t/s` | `31.4 t/s` | *SSD-stream* / **`0 MB`** |
| **`Gemma 4 31B-it` × `llama-server`** (`UD-Q4_K_XL` + `MTP`, `q8_0 KV`) | `13/16 (81.2%)` | **`6/6`**, `502.30s`, **`1` err** | *не прогон.* | `261` / `17.2 t/s` | `29.3 t/s` | `20.8–30.2 GiB` / `1.5→6.8G` |
| **`Inkling-2-Mini` × `llama-server`** (`IQ4_NL`, `q8_0 KV`) | **`14/16 (87.5%)`** | **`6/6`**, `802.06s`, **`36` turns** | *не прогон.* | `60.1` / `8.0 t/s` | `19.7 t/s` | `17.5–20.2 GiB` / **`0 MB`** |
| **`Qwen3.6-35B-A3B` × `llama-server`** (`UD-Q4_K_XL`, `q8_0 KV`) | `8/16 (50.0%)`† | `5/6`, `262.80s`, `14` errs | *не прогон.* | `1 339` / `52.3 t/s` | **`64.7 t/s`** | `21.7–23.9 GiB` / **`0 MB`** |

*\*Сравнение `Strata` vs `llama-server` vs `MLX` на `opencode`: [2026-12-21-agent-benchmarks-opencode-pi.md](./benchmarks/2026-12-21-agent-benchmarks-opencode-pi.md) (`Strata` — единственный бекенд с `12/12` и `0` таймаутов).*
*†У `Gemma 4 26B-A4B-it` (6×) и `Qwen3.6-35B-A3B` (8×) все провалы в `Eval Suite v1` вызваны обрезкой `finish=length` на `4096` tok (overthinking).*

---

## 1. Подробный разбор движков (Цикл 1, `Qwen4-35B-A3B`)

| Задача / приоритет | Рекомендуемый движок | Почему | Ограничения |
| --- | --- | --- | --- |
| **Максимальная скорость и длинный контекст (`64K–128K`) на `Qwen4-35B-A3B`** | **[Strata](./engines/strata.md)** (`0.1.85-metal`, `q4_lite`) | Быстрее всех на prefill (`1 855 t/s` @ 16K, `1 760 t/s` @ 66K) и генерации (`64–72 t/s`), оставляет **`9.1–11.4 GiB` свободной Metal VRAM** за счёт SSD-стриминга 11.5 GB N-gram таблицы (`--ple-io direct`) | Требует сборки под геометрию (`-DSTRATA_GEOMETRY=q4_lite`) и одноразовой подготовки `trunk40.gguf` (+22 GB на диске) |
| **Быстрый запуск MLX-моделей без перепаковки и лучший warm prefix cache** | **[MLX / mlx-lm](./engines/mlx-lm.md)** (`mlx 0.33.0`) | Старт за `3s`, prefill в **1.6–2.0x** быстрее `llama.cpp`, минимальный warm `TTFT = 154 ms`, на `4bit-text` (`4.5 bpw`) качество **15/16** — паритет с `UD-Q4_K_XL` | Для `Qwen4-35B-A3B` пока нужна dev-ветка PR `#2140` (`0.32.3.dev33+g27402086c`); нет `/metrics` |
| **Универсальный релизный стандарт для любого GGUF** | **[llama.cpp](./engines/llama-cpp.md)** (`1.2.0`) | Запускает любой GGUF напрямую без пересборки и перепаковки, компактный RSS (`27.4 GiB`), стабильный `95x` prefix cache (`173 ms`), встроенный Prometheus `/metrics` | Медленнее `Strata` и `MLX` на prefill (`~960–1010 t/s`) и на генерации (`52.4–54.7 t/s`) |

---

## 2. Сводные цифры всех замеров (`Qwen4-35B-A3B`)

### A. Единый HTTP API бенчмарк (`configs/bench-http-api.py --suite standard`, `127.0.0.1:8080`)

Токенизация и начало вывода при `temperature = 0.0` совпали посимвольно на всех трёх движках.

| Сценарий (`Prompt tok`) | `llama-server 1.2.0` (`UD-Q4_K_XL`, `q8_0 KV`) | `mlx_lm.server` (PR `#2140`, `4bit-text`) | `Strata 0.1.85-metal` (`UD-Q4_K_XL`, `int8 KV`, `ple-io direct`) |
| --- | ---: | ---: | ---: |
| `short_cold` (`576` tok) `TTFT` / `tg` (`ITL`) | `572.6 ms` / `53.4 t/s` (`18.7 ms`) | `599.5 ms` / **`61.7 t/s`** (`16.2 ms`) | **`457.5 ms`** / `60.4 t/s` (`16.6 ms`) |
| `medium_cold` (`4 124` tok) `TTFT` / `tg` (`ITL`) | `4 090.6 ms` / `52.6 t/s` (`19.0 ms`) | `2 617.5 ms` / `56.4 t/s` (`17.8 ms`) | **`2 334.3 ms`** / **`64.5 t/s`** (`15.5 ms`) |
| `long_cold` (`16 188` tok) `TTFT` / `tg` (`ITL`) | `16 852.2 ms` / `52.4 t/s` (`19.1 ms`) | `10 381.0 ms` / `54.8 t/s` (`18.3 ms`) | **`8 726.7 ms` (`1 855 t/s`)** / **`68.0 t/s`** (`14.7 ms`) |
| `prefix_cache` (`16 150` cold → `16 152` warm) | `16.48s` → `173.1 ms` (**95.2x**) / `52.5 t/s` | `9.79s` → **`154.0 ms`** (**63.6x**) / `57.7 t/s` | `8.83s` → `261.7 ms` (**33.7x**) / **`67.4 t/s`** (пик `72.3`) |
| Старт / RSS после прогона | `3s` / **`27.4 GiB`** | `3s` / `30.0 GiB` | `5s` / `30.0 GiB` (`strata`) + `0.17 GiB` (`server.py`) |
| Свободно Metal VRAM (`MTL0 = 40.2 GB`) | `~3.2 GiB` | `~6.4 GB` | **`11.4 GiB`** (`32K`) / **`9.1 GiB`** (`128K`) |
| Новый swap / сокеты (`lsof -a`) | `0 MB` / `127.0.0.1` only | `0 MB` / `127.0.0.1` only | `0 MB` / `127.0.0.1` only (`strata` = 0 сокетов) |

### B. Микро-бенчмарки, KV-кэш и длинный контекст

| Эксперимент | Ключевой результат | Отчёт |
| --- | --- | --- |
| `llama-bench` baseline (`0 / 4K / 16K`, `q8_0 KV`) | `pp512: 1 140 t/s` (`934 t/s` @ 16K), `tg128: 54.4–55.1 t/s` без просадки, swap `0.00M` | [2026-12-20-llama-cpp-qwen4-35b-a3b-baseline.md](./benchmarks/2026-12-20-llama-cpp-qwen4-35b-a3b-baseline.md) |
| `llama.cpp` `32K` + KV `f16` vs `q8_0` vs `q4_0` + 31K Passkey/NIAH | На `d=32768` **`q8_0` (`54.2 t/s`) быстрее `f16` (`49.4 t/s`) на +9.7%** и экономит 43–46% памяти контекста (`493 MiB` @ 32K, `1 768 MiB` @ 128K); **18/18 PASS (100%)** на `~31K` (`classic` + `varied`, 3 позиции) во всех трёх KV-форматах | [2026-12-20-llama-cpp-kv-cache-and-passkey.md](./benchmarks/2026-12-20-llama-cpp-kv-cache-and-passkey.md) |
| `mlx_lm.benchmark` vs `llama-bench` (`512` → `32K`) | `MLX` (`4bit-text`): `pp` до **`1 997 t/s`** (`1 824 t/s` @ 32K, **~2.0x** vs `llama-bench`), `tg128: 60.4–63.0 t/s` (+11.5–14.4%), пик памяти `32.3–34.5 GB` | [2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md](./benchmarks/2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md) |
| `Strata` `128K`-окно + реальный `66 382`-токеновый NIAH | **PASS** (`718394` среди 1 300 уникальных записей), prefill **`1 760.1 t/s`** (`37.7s`), генерация **`64.3 t/s`** (`428` tok), **`9.1 GiB` свободной Metal VRAM**, `0 MB` нового свопа | [2026-12-20-strata-vs-llama-cpp-vs-mlx-qwen4-35b-a3b.md](./benchmarks/2026-12-20-strata-vs-llama-cpp-vs-mlx-qwen4-35b-a3b.md) |

### C. Практическая оценка качества ([Eval Suite v1](./prompts/eval-suite-v1.md), 16 автопроверяемых задач)

| Категория | `llama-server` (`UD-Q4_K_XL`, ~4.9 bpw) | `mlx_lm.server` (`4bit-text`, 4.5 bpw) | Вывод |
| --- | ---: | ---: | --- |
| `coding` (Python unit-тесты + live SQLite) | **6 / 6 (100%)** | **6 / 6 (100%)** | Отличный локальный кодер |
| `ifeval` (raw JSON, русский формат, CSV, tool-call) | **4 / 4 (100%)** | **4 / 4 (100%)** | Строгие форматы и русский без сбоев |
| `extraction` (русское ТЗ, diff конфигов) | **2 / 2 (100%)** | **2 / 2 (100%)** | Без галлюцинаций |
| `math_logic` (комбинаторика, Байес, логика, trace) | **3 / 4 (75%)** | **3 / 4 (75%)** | Обе упёрлись в `max_tokens=4096` на ручном переборе `math_combinatorics` |
| **Итого / скорость прохождения** | **15 / 16 (93.8%)** / `4m 28s` (`54.5 t/s`) | **15 / 16 (93.8%)** / **`3m 36s`** (`59.7 t/s`) | **Полный паритет качества**, `MLX` на ~20% быстрее |

Подробно: [2026-12-20-eval-qwen4-llama-vs-mlx.md](./benchmarks/2026-12-20-eval-qwen4-llama-vs-mlx.md) и карточка модели [qwen4-35b-a3b.md](./models/qwen4-35b-a3b.md).

---

## 3. Главные инженерные находки и «грабли»

1. **Архитектура `Qwen4-35B-A3B` объясняет всё поведение памяти:** это гибрид **30 рекуррентных слоёв** (`Gated DeltaNet`, фиксированные `63 MiB`) + **10 слоёв внимания** (`QSA`) + **20B таблица N-gram эмбеддингов** (`~11.5 GB`). Нативный контекст — **`1 048 576` (1M)**, поэтому запуск `llama.cpp` без явного `-c` пытался выделить `~25.6 GiB` KV и сразу падал в Metal OOM, тогда как при явном `-c 32768–131072` KV-кэш занимает всего `0.49–1.77 GiB` (`q8_0`).
2. **`llama.cpp`:**
   - Дефолт для `Qwen4`: `-ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --offline --metrics`.
   - `llama-passkey` в `1.2.0` игнорирует `-c 32768` на 1M-моделях (падает в OOM); для NIAH использовать `llama-completion -no-cnv`.
3. **`MLX` (`mlx-lm`):**
   - Предпочитать текстовые конвертации со стандартным токенизатором (`mlx-community/Qwen4-35B-A3B-4bit-text`) без `--trust-remote-code`.
   - Ограничивать встроенный мульти-сессионный кэш флагом `--prompt-cache-size 4`, чтобы не раздувать RSS.
   - Результаты `Qwen4` сняты на PR `#2140` — нужен повторный контрольный замер после выхода стабильного релиза PyPI.
4. **`Strata` на Apple Silicon Unified Memory:**
   - **Обязательно** указывать `--mmap-experts --expert-cache 64 --prefill auto` (PC-флаг `--expert-cache auto` без `--mmap-experts` создаёт две копии экспертов ~44 GB и уводит macOS в `18 GB` swap!).
   - **Обязательно** выставлять `STRATA_CACHE_MESSAGE_BOUNDARY=1` для `Qwen4` (иначе служебный 13-токеновый turn `Reasoning effort...` отключает дефолтный `prompt_cache_root`).
   - `--ple-io direct` читает 11.5 GB N-gram таблицу прямо с SSD без загрузки в RAM — главный источник запаса в `9–11 GiB` Metal VRAM.
5. **Thinking-модели (`Qwen4`):** по умолчанию выводят первые токены в `delta.reasoning_content` (а не в `delta.content`), и на задачах перебора могут расходовать весь `max_tokens`. Для быстрого ответа без длинных рассуждений передавать `chat_template_kwargs: {"enable_thinking": false}` или `{"reasoning_effort": "low"}`.

---

## 4. Шпаргалка запуска (строго офлайн, `127.0.0.1:8080`)

### `Strata` (максимум скорости + `128K` на `Qwen4-35B-A3B`)

```bash
STRATA_SRC="$HOME/.local/src/Strata"
WORK="$HOME/.local/share/strata-bench/qwen4-ud-q4_k_xl"
PYTHONPATH="${STRATA_SRC}/terminal:${STRATA_SRC}/engine/third_party/strata-gguf-py" \
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
  "$HOME/.venvs/mlx-lm/bin/python" -m serve.server \
  --engine strata \
  --config "${WORK}/strata-32k-int8-mac.json" \
  --tokenizer "${WORK}/pack-trunk40/tokenizer" \
  --offline --host 127.0.0.1 --port 8080
```

### `MLX` (`mlx_lm.server`, быстрый старт без перепаковки)

```bash
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 "$HOME/.venvs/mlx-lm/bin/mlx_lm.server" \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --host 127.0.0.1 --port 8080 --prompt-cache-size 4 --log-level INFO
```

### `llama.cpp` (`llama-server`, универсальный релизный GGUF-стандарт)

```bash
llama-server \
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics
```

---

## 5. Инструменты воспроизводимости в репозитории

- **Единый HTTP API бенчмарк (0 зависимостей, loopback-only):** [configs/bench-http-api.py](./configs/bench-http-api.py)
- **Автопроверяемый Eval Suite v1 (16 задач):** [configs/eval-quality-suite.py](./configs/eval-quality-suite.py) + описание [prompts/eval-suite-v1.md](./prompts/eval-suite-v1.md)
- **Агентский бенчмарк Agent Suite v1 (6 задач без Docker, `opencode` / `pi`):** [configs/bench-agent-suite.py](./configs/bench-agent-suite.py) + описание [prompts/agent-suite-v1.md](./prompts/agent-suite-v1.md)
- **Методика замеров:** [benchmarks/methodology-and-standards.md](./benchmarks/methodology-and-standards.md)
- **Сырые артефакты + `reproduce.md` для каждого эксперимента:** [benchmarks/artifacts/](./benchmarks/artifacts/)

## 6. Дополнения из Цикла 2

### Агентские бенчмарки (`Agent Suite v1`, `opencode v2.6.4` vs `pi v1.5.2`)

- **`pi` быстрее `opencode` в `3.0–5.1×` на `Qwen4-35B-A3B`** (стартовый промпт `~1.5K` vs `~9.3K` tok).
- **`Strata`:** единственный бекенд с **`12/12 (100%)` и `0` таймаутов** (`pi`: `137.24s`, `opencode`: `409.40s`, `0.0 MB` swap).
- **`llama-server + pi`:** лучшее время **`123.86s` (`6/6`)** и лучший cache hit rate (`87.4%` / `93.3%`).
- **`MLX + opencode`:** с `--prompt-cache-size 4` ушёл в `+2 235 MB` swap и `3` таймаута (`877.91s`).
- Подробнее: [2026-12-21-agent-benchmarks-opencode-pi.md](./benchmarks/2026-12-21-agent-benchmarks-opencode-pi.md).

### `meta-models/Muse-Glimmer-1.5-30B` (dense 27.85B, GGUF + **DFlash-2**)

- Без drafter упирается в память (`9.92–16.01 t/s`, `pp 286–376 t/s`); **DFlash-2 (`1.9 GB`)** ускоряет `UD-Q6_K_XL` в **`2.5–4.7×`** (`24.7 t/s` avg на `Eval Suite v1`, пик `46.8 t/s`, `+2.2 GiB` RSS).
- **`UD-Q6_K_XL + DFlash-2`:** **`15/16 (93.8%)`** (`coding 6/6`) в `Eval Suite v1` и **`12/12 (100%)`** с **`0/102` ошибок tool-calling** в `Agent Suite v1` (`pi`: `486.98s`, cache `84.3%`; `opencode`: `1 021.89s`, `5/6 ≤ 240s`, cache `86.2%`, `swap_d ≤ 0`).
- По скорости в агентском цикле уступает MoE `Qwen4-35B-A3B` (`3.5–3.9×` на `pi`, `1.6–2.5×` на `opencode`), но превосходит по дисциплине tool-calling.
- Подробнее: [2026-12-21-muse-glimmer-1.5-30b-quants-dflash.md](./benchmarks/2026-12-21-muse-glimmer-1.5-30b-quants-dflash.md) и карточка [models/muse-glimmer-1.5-30b.md](./models/muse-glimmer-1.5-30b.md).

### Расширение пула моделей (`llama.cpp 1.2.0`, `q8_0 KV`, `-c 32768`, `--no-mmproj`)

| Модель (квант / режим) | Тип | `15–17K` (`pp` / `tg`) | `Short` `tg` | RSS (старт / пик) | `Eval Suite v1` | `Agent Suite v1` (`pi`, 6 задач) |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| **`Qwen4-35B-A3B`** (`UD-Q4_K_XL`, референс) | MoE `35B/3B` | `~960–1 010` / **`52.4 t/s`** | `53.4 t/s` | `27.4 GiB` | **`15/16 (93.8%)`** | **`6/6`**, **`123.86s`**, `0 MB` swap |
| **`Qwen3.6-35B-A3B`** (`UD-Q4_K_XL`) | MoE `35B/3B` | **`1 339.1`** / `52.3 t/s` | **`64.7 t/s`** | `21.7 / 23.9 GiB` | `8/16 (50.0%)*` | `5/6`, `262.80s`, `14` errs, `0 MB` swap |
| **`Muse-Glimmer-1.5-30B`** (`UD-Q6_K_XL` + `DFlash-2`, референс) | Dense `27.9B` | — / `24.7 t/s` avg | пик `46.8 t/s` | `+2.2 GiB` drafter | **`15/16 (93.8%)`** | **`6/6`**, `486.98s`, **`0` errs**, `0 MB` swap |
| **`Gemma 4 26B-A4B-it`** (`UD-Q4_K_XL`) | MoE `26B/4B` | **`1 194.8`** / `42.3 t/s` | `53.9 t/s` | **`16.9 / 19.5 GiB`** | `10/16 (62.5%)*` | **`6/6`**, `382.46s`, `5` errs, `0 MB` swap |
| **`Gemma 4 31B-it`** (`UD-Q4_K_XL` + **MTP**) | Dense `31B` + MTP | `260.8` / `17.2 t/s` | `29.3 t/s` | `20.8 / 30.2 GiB` | `13/16 (81.2%)` | **`6/6`**, `502.30s`, **`1` err**, `swap 1.5→6.8G` |
| **`Inkling-2-Mini`** (`IQ4_NL`) | Looped MoE `26.4B/3.4B` | **`60.1`** / **`8.0 t/s`** | `19.7 t/s` | `17.5 / 20.2 GiB` | **`14/16 (87.5%)`** | **`6/6`**, `802.06s`, **`36` turns / `32` tools**, `0 MB` swap |

*\*Все 6 провалов `Gemma 4 26B-A4B-it` и все 8 провалов `Qwen3.6-35B-A3B` — обрезка `finish=length` на `4096` tok (overthinking).*

- **Вывод по пулу:** **`Qwen4-35B-A3B`** (`Strata` / `llama-server`) остаётся лучшим универсальным выбором на 48 GB (максимум скорости без просадки + `15/16` + `123.86s` в `pi`). **`Qwen3.6-35B-A3B`** даже быстрее на `llama-server` (`64.7 t/s` short, `1 339 t/s` @ 16K), но тонет в overthinking (`8/16`) и ошибается в `pi` (`5/6`, `14` errs) — огромный шаг вперёд у `Qwen4`. Для dense **`Gemma 4 31B-it`** drafter **MTP (`514.7 MB`)** обязателен (ускоряет в **`1.7–2.5×`**, `13/16`, всего `1` tool error в `pi`). **`Gemma 4 26B-A4B-it`** — самая лёгкая (`16.9–19.5 GiB`, `42–54 t/s`, `6/6` за `382.46s`), но требует большего лимита `max_tokens`. **`Inkling-2-Mini`** показала отличное качество (`14/16`, рекордные `36` turns в `pi`), но на `15.3K` cold prompt в `llama.cpp 1.2.0` проседает до `60.1 t/s` prefill (`TTFT = 254.6s`).
- Подробнее: [2026-12-22-model-pool-gemma4-and-inkling2.md](./benchmarks/2026-12-22-model-pool-gemma4-and-inkling2.md).

### `Gemma 4 26B-A4B-it` + MTP (`461.8 MB`, `llama.cpp 1.2.0`)

- **Рекорд скорости MoE на `llama-server`:** `short` `53.9 →` **`95.4 t/s`** (пик **`101.0 t/s`**, warmup **`108.3 t/s`**), `4K`: **`79.9 t/s`** (`1 575 t/s` pp), `17K`: **`55–64 t/s`**, RSS `17.3–19.8 GiB` (`+0.3 GiB`), `0 MB` swap.
- **`Eval Suite v1`:** `10/16` (те же 6× `finish=length` на `4096` tok, но **~2× быстрее**); **`Agent Suite v1` (`pi`):** **`6/6`** за **`288.16s`** (−25% к времени без MTP, `swap_d ≤ 0`).
- Артефакты: [gemma-4-26b-a4b-ud-q4kxl-mtp/](./benchmarks/artifacts/2026-12-22-model-pool/gemma-4-26b-a4b-ud-q4kxl-mtp/).

### SSD-стриминг `Strata` (>48 GB): `Qwen3.8-Flash-Next Gyro-S` (`58.5 GB`)

- **`STRATA_METAL_STREAM=1`** (без `--spec 2` и `--expert-cache 64`) работает **без свопа** (`0.0 MB` нового): `short` `31.4 t/s`, `4K–16K` **`710–712 t/s` prefill / `33.1–33.4 t/s` decode**, prefix cache `37.4×` (`612 ms`).
- **`Eval Suite v1`:** **`13/16 (81.2%)`** (**0 обрезок `finish=length`**); **`Agent Suite v1` (`pi`):** **`6/6`** за **`452.73s`** (`53` turns, `49` tools, `2` errs, `swap_d ≤ 0`).
- Подробнее: [2026-12-22-strata-ssd-streaming-gyro-s.md](./benchmarks/2026-12-22-strata-ssd-streaming-gyro-s.md) и карточка [models/qwen3.8-flash-next-gyro-s.md](./models/qwen3.8-flash-next-gyro-s.md).

## 7. Что дальше

Следующие этапы (`Qwen3.6-35B-A3B` уже скачана на диск, прогон отложен; опционально `Gemma 4 26B-A4B-it` с MTP / `--max-tokens 8192`, MLX-сравнение для `Muse-Glimmer-1.5-30B`, SSD-стриминг `Strata` >48 GB, интеграции в `workflows/`, замер питания/температуры лидеров и отложенный перепрогон `MLX` после релиза `qwen4_moe`) ведутся в [RESEARCH.md](./RESEARCH.md).
