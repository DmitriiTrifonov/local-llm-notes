# Research Log: Локальные LLM на Apple M5 Pro (48 GB)

Главная точка входа по ходу исследования: что уже проверено, что делается сейчас, какие артефакты сохранены и что делаем дальше.

- **Сводный отчёт по итогам цикла 1 (`llama.cpp` vs `MLX` vs `Strata`):** [SUMMARY.md](./SUMMARY.md)
- **Цель:** подобрать оптимальный локальный стек (движок, формат весов, параметры запуска и инструменты оценки) для работы с LLM на [MacBook Pro (Apple M5 Pro, 48 GB)](./hardware/macbook-pro-m5-pro-48gb.md).
- **Жёсткие ограничения:** только open-source движки без телеметрии и фоновых обращений в сеть (`--offline`, `HF_HUB_OFFLINE=1`, `127.0.0.1`). Без `Ollama`, `LM Studio` и проприетарных раннеров.

---

## Сейчас в работе (In Progress)

- [x] **Цикл 1 завершён:** полный сравнительный разбор `llama.cpp` vs `MLX` vs `Strata` на `Qwen4-35B-A3B` (скорость, `32K–128K` контекст, память/swap, офлайн-аудит и качество) сведён в [SUMMARY.md](./SUMMARY.md).
- [ ] **Цикл 2 (в плане):**
  - Агентские бенчмарки на харнессах **`opencode` (`v2.6.4`)** и **`pi` (`v1.5.2`)** против локальных бекендов (`llama.cpp`, `MLX`, `Strata`).
  - Расширение пула моделей: **`meta-models/Muse-Glimmer-1.5-30B`** (разные квантизации), **`Gemma 4`** (`26B-A4B` MoE и `31B` dense) и другие кандидаты под 48 GB Unified Memory.

---

## Сделано (Done)

| Дата | Шаг | Ключевой результат | Заметка / Артефакты |
| --- | --- | --- | --- |
| 2026-12-20 | Снят профиль железа | Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory; стоковый лимит `MTL0` = `38 338 MiB` (`40 200.90 MB`), `iogpu.wired_limit_mb = 0` | [macbook-pro-m5-pro-48gb.md](./hardware/macbook-pro-m5-pro-48gb.md) |
| 2026-12-20 | Разобран первый запуск `llama.cpp 1.2.0` на `Qwen4-35B-A3B-UD-Q4_K_XL` | Веса (`33.74 GiB`) + авто-`mmproj` (`861 MiB`) оставляют всего ~2.5 GiB в Metal; `-c 32768 -fa on -ctk q8_0 -ctv q8_0` устранили OOM на первом промпте | [llama-cpp.md](./engines/llama-cpp.md) |
| 2026-12-20 | Зафиксирована методика замеров и стандарты тестов | Определены уровни оценки (скорость движка, HTTP API, деградация квантов, eval-наборы) и строгий offline-стек (`llama.cpp` vs `MLX`) | [methodology-and-standards.md](./benchmarks/methodology-and-standards.md) |
| 2026-12-20 | Первый офлайн baseline `llama-bench` (`Qwen4-35B-A3B-UD-Q4_K_XL`) | `pp512`: `1140 t/s` (`934 t/s` @ 16K), `tg128`: `54.4–55.1 t/s` без просадки от `0` до `16K`, swap `0.00M` | Отчёт: [2026-12-20-llama-cpp-qwen4-35b-a3b-baseline.md](./benchmarks/2026-12-20-llama-cpp-qwen4-35b-a3b-baseline.md)<br>Артефакт: [llama-bench.txt](./benchmarks/artifacts/2026-12-20-llama-cpp-qwen4-35b-a3b-baseline/llama-bench.txt) |
| 2026-12-20 | Тюнинг `llama.cpp`: `32K`, KV-кэш (`f16` vs `q8_0` vs `q4_0`) и Passkey/NIAH | На `d=32768` `q8_0`/`q4_0` обходят `f16` по генерации на +9.7% (`54.2` vs `49.4 t/s`, swap `0.00M`); `Qwen4` — гибрид (30 рекуррентных + 10 attention слоёв, контекст 32K всего `493 MiB` в `q8_0`); 18/18 PASS (100%) на ~31K (`classic` + `varied`); зафиксирован баг `llama-passkey` (игнорирует `-c` на 1M-модели) | Отчёт: [2026-12-20-llama-cpp-kv-cache-and-passkey.md](./benchmarks/2026-12-20-llama-cpp-kv-cache-and-passkey.md)<br>Артефакты: [artifacts/2026-12-20-llama-cpp-kv-cache-and-passkey/](./benchmarks/artifacts/2026-12-20-llama-cpp-kv-cache-and-passkey/) |
| 2026-12-20 | Единый офлайн-бенчмарк HTTP API + baseline `llama-server` | Написан stdlib-раннер `configs/bench-http-api.py` (строго loopback, `TTFT`/`ITL`/`pp`/`tg`, prefix cache, `lsof -a`, `/metrics`); на `llama-server` (`q8_0`, `-c 32768`): `tg = 52.4–53.4 t/s` (`ITL = 18.7–19.1 ms`), prefix cache на `16K` ускорил `TTFT` в **95.2x** (`16.5s → 173 ms`), `0` внешних сокетов | Скрипт: [bench-http-api.py](./configs/bench-http-api.py)<br>Отчёт: [2026-12-20-llama-server-http-api-baseline.md](./benchmarks/2026-12-20-llama-server-http-api-baseline.md)<br>Артефакты: [artifacts/2026-12-20-llama-server-http-api-baseline/](./benchmarks/artifacts/2026-12-20-llama-server-http-api-baseline/) |
| 2026-12-20 | Тест `MLX` (`mlx-lm` PR `#2140` / `mlx 0.33.0`) и сравнение `llama.cpp` vs `MLX` на `Qwen4-35B-A3B` | `MLX` быстрее на prefill в **1.6–2.0x** (`1 824–1 997 t/s` в `mlx_lm.benchmark`; `16K` HTTP TTFT `10.4s` vs `16.9s`) и на генерации на **+5–15%** (`60.4–63.0 t/s` micro / `54.8–61.7 t/s` HTTP vs `52.4–53.4 t/s`), warm prefix cache `154 ms` vs `173 ms`, `0` внешних сокетов; ⚠️ использована ветка PR `#2140` (`0.32.3.dev33+g27402086c`), нужен повторный прогон после стабильного релиза | Настройка: [mlx-lm.md](./engines/mlx-lm.md)<br>Отчёт: [2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md](./benchmarks/2026-12-20-llama-cpp-vs-mlx-qwen4-35b-a3b.md)<br>Артефакты: [artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/](./benchmarks/artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/) |
| 2026-12-20 | Оценка качества (`Eval Suite v1`, 16 автопроверяемых задач): `UD-Q4_K_XL` vs `MLX 4bit-text` | Полный паритет **15/16 (93.8%)** у обоих (`coding` 6/6, `ifeval` 4/4, `extraction` 2/2, `math_logic` 3/4 — оба упёрлись в `max_tokens=4096` на переборе `math_combinatorics`); `MLX` прошёл набор на ~20% быстрее (`3m 36s` / `59.7 t/s` vs `4m 28s` / `54.5 t/s`); оформлена карточка модели | Набор: [eval-suite-v1.md](./prompts/eval-suite-v1.md)<br>Раннер: [eval-quality-suite.py](./configs/eval-quality-suite.py)<br>Отчёт: [2026-12-20-eval-qwen4-llama-vs-mlx.md](./benchmarks/2026-12-20-eval-qwen4-llama-vs-mlx.md)<br>Модель: [qwen4-35b-a3b.md](./models/qwen4-35b-a3b.md)<br>Артефакты: [artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/](./benchmarks/artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/) |
| 2026-12-20 | Сборка и тест `Strata` (`0.1.85-metal`, коммит `1503ce9`) на `Qwen4-35B-A3B` (32K HTTP + 128K/66.4K NIAH) | Лидер по скорости среди 3 движков: `16K` cold `8.73s` (`1 855 t/s`, 1.93x vs `llama-server`), `tg = 64–68 t/s` (пик `72.3 t/s` с lookup drafting), warm prefix cache `262 ms` (`STRATA_CACHE_MESSAGE_BOUNDARY=1`), `66.4K` NIAH в `128K`-окне: **PASS**, `1 760 t/s` prefill, `64.3 t/s` decode, **`9.1 GiB` свободной Metal VRAM** (`--ple-io direct`), `0 MB` нового свопа с `--mmap-experts --expert-cache 64`, `0` внешних сокетов | Настройка: [strata.md](./engines/strata.md)<br>Отчёт: [2026-12-20-strata-vs-llama-cpp-vs-mlx-qwen4-35b-a3b.md](./benchmarks/2026-12-20-strata-vs-llama-cpp-vs-mlx-qwen4-35b-a3b.md)<br>Артефакты: [artifacts/2026-12-20-strata-qwen4-35b-a3b/](./benchmarks/artifacts/2026-12-20-strata-qwen4-35b-a3b/) |

---

## Что делать дальше (Next / Backlog)

1. **Агентские бенчмарки на харнессах `opencode` и `pi` (приоритет, обязательно)**
   - Использовать локально установленные **`opencode` (`v2.6.4`)** и **`pi` (`v1.5.2`)** как дефолтные агентские харнессы против наших локальных бекендов (`llama-server`, `mlx_lm.server`, `Strata` на `127.0.0.1:8080`).
   - *Варианты наборов задач (на подумать и выбрать связку):*
     - **`Harbor` (`harbor-framework/harbor`) + фиксированный срез `Terminal-Bench 2.0` (10–15 задач)** — главный индустриальный стандарт для CLI-агентов (детерминированная `pytest`-проверка итогового состояния контейнера, адаптеры под `opencode` и `pi`; на 48 GB запускать строго в `-n 1` и с лимитом Docker `2–4 GB`).
     - **Фиксированный срез `SWE-bench Verified` / `Lite` (10–15 задач через `Harbor`)** — реальные многофайловые GitHub-issue и скрытые test suites.
     - **`Aider Polyglot` (срез 15–30 задач)** — проверка формата правок кода на нескольких языках (`Python`/`TS`/`Go`/`Rust`/`C++`).
     - **`BFCL`** — быстрый тест чистого tool-calling без Docker (отделяет ошибки модели от багов харнесса).
     - **Лёгкий без-Docker локальный набор (6–8 задач в `/tmp`)** — для быстрого скрининга квантов (`Muse-Glimmer`, `Gemma 4` и др.) с нулевым оверхедом RAM на Docker и чистым замером `prefix cache` / `vm.swapusage`.
   - Снимать метрики по парам `(модель × бекенд × харнесс)`: `pass@1`, количество ходов и tool-вызовов, доля битых/невалидных tool calls, общее время wall-clock, реальная эффективность prefix cache в многоходовых сессиях, пик RAM/VRAM и `vm.swapusage`.
   - *Артефакт на выходе:* сценарий и конфиги подключения в `workflows/` и `configs/`, методика агентского набора в `prompts/`, сравнительная таблица в `benchmarks/YYYY-MM-DD-agent-benchmarks-opencode-pi.md` + сырые артефакты и `reproduce.md`.

2. **Исследование `meta-models/Muse-Glimmer-1.5-30B` (сравнение квантизаций и движков)**
   - Источник: [meta-models/Muse-Glimmer-1.5-30B](https://huggingface.co/meta-models/Muse-Glimmer-1.5-30B) (Apache 2.0, `30B`, архитектура `muse_glimmer`).
   - Сравнить разные квантизации GGUF (`unsloth/Muse-Glimmer-1.5-30B-GGUF`, `meta-models/Muse-Glimmer-1.5-30B-GGUF`, `ggml-org/Muse-Glimmer-1.5-30B-GGUF` — например, `Q4_K_M` / `UD-Q4_K_XL` vs `Q6_K` / `Q8_0`) и MLX (`mlx-community/Muse-Glimmer-1.5-30B-MLX-4bit` / `oQ4e`).
   - Прогнать `llama-bench` / `mlx_lm.benchmark`, [bench-http-api.py](./configs/bench-http-api.py), [eval-quality-suite.py](./configs/eval-quality-suite.py) и агентский бенч на `opencode` / `pi`.
   - *Артефакт на выходе:* карточка модели `models/muse-glimmer-1.5-30b.md`, отчёт сравнения квантов и движков в `benchmarks/` + сырые артефакты и `reproduce.md`.

3. **Исследование линейки `Gemma` и других моделей под 48 GB Unified Memory**
   - **`Gemma 4`:** `google/gemma-4-26B-A4B-it` (MoE 26B / 4B активных — `unsloth/gemma-4-26B-A4B-it-GGUF`) и `google/gemma-4-31B-it` (dense 31B — прямое сравнение dense vs MoE по скорости, памяти и агентскому качеству на 48 GB).
   - **Другие кандидаты под 48 GB:** сравнить на той же линейке (HTTP API + `Eval Suite v1` + агентские задачи `opencode`/`pi`) перспективные локальные модели кодинга/агентов (например, `Inkling-2-Mini`, `Qwen3.6-35B-A3B` / `Qwen3.8-Flash-Next` и др.).
   - *Артефакт на выходе:* карточки моделей в `models/`, сводные сравнения в `benchmarks/` + сырые артефакты и `reproduce.md`.

4. **Тест SSD-стриминга экспертов `Strata` на модели крупнее 48 GB Unified Memory**
   - Проверить реальную скорость (`pp`/`tg`), `vm.swapusage` и качество (`eval-quality-suite.py` + агентские задачи) при запуске крупной MoE-модели >48 GB (например, `Qwen3.8-Flash-Next` или `Tencent Hy4-Flash`) в режиме `STRATA_METAL_STREAM=1` с `--mmap-experts` и experts-копией на внутреннем SSD.
   - *Артефакт на выходе:* отчёт в `benchmarks/YYYY-MM-DD-strata-ssd-streaming.md`, карточка модели в `models/` + сырые артефакты и `reproduce.md`.

5. **Интеграция локального API в рабочие флоу (`workflows/` и `configs/`)**
   - Оформить переносимые скрипты запуска выбранных пресетов (`Strata` / `MLX` / `llama-server`) в `configs/` и практические гайды подключения локального `127.0.0.1:8080` к `opencode` и `pi` в `workflows/` (OpenAI + Anthropic `/v1/messages` API, управление `reasoning_effort` / `enable_thinking`, настройка prefix cache).
   - *Артефакт на выходе:* скрипты в `configs/` и сценарии в `workflows/`.

6. **Дополнительная проверка качества `Strata` и длинных eval-наборов (опционально)**
   - Прогнать [eval-quality-suite.py](./configs/eval-quality-suite.py) против `Strata` (в т.ч. с `enable_thinking=false` / `reasoning_effort=low` для измерения скорости без overthinking) и при желании сравнить с общепринятыми тестами (`llama-perplexity`, `IFEval` через `lm-evaluation-harness`).
   - *Артефакт на выходе:* сравнительный отчёт в `benchmarks/` + артефакты и `reproduce.md`.

7. **Тюнинг памяти macOS (`iogpu.wired_limit_mb`, опционально)**
   - Проверить влияние `iogpu.wired_limit_mb` (например, `40960`) на стабильность плотных моделей >35–40 GiB (актуально для `Q8_0` 30B или dense 31B моделей).

---

## Планы на будущее (Deferred / Future)

- **Повторный замер `MLX` после выхода стабильного релиза `mlx-lm` с поддержкой `qwen4_moe`**
  - *Триггер:* слияние [`ml-explore/mlx-lm#2140`](https://github.com/ml-explore/mlx-lm/pull/2140) и выход официального релиза `mlx-lm` в PyPI.
  - *Что сделать:* обновить `~/.venvs/mlx-lm` с временной PR-ветки `0.32.3.dev33+g27402086c` на стабильный релиз и перепрогнать `mlx_lm.benchmark` + [bench-http-api.py](./configs/bench-http-api.py) на `Qwen4-35B-A3B-4bit-text` (плюс при желании проверить `--prompt-cache-size` и `--kv-bits 8`), чтобы подтвердить и обновить сравнение с `llama.cpp`.

---

## Журнал решений (Decision Log)

| Дата | Решение | Обоснование |
| --- | --- | --- |
| 2026-12-20 | Исключить `Ollama` и `LM Studio` | Требование приватности: никаких движков с телеметрией, проприетарными бинарниками и фоновыми запросами в интернет |
| 2026-12-20 | Базовый стек сравнения: `llama.cpp` vs `MLX` | Оба open-source, нативно поддерживают Metal на Apple Silicon, полностью работают офлайн |
| 2026-12-20 | Добавить `Strata` (`Niko1221/Strata`) как отдельный условный этап после `MLX` | Open-source (MIT, офлайн, Metal), но заточен под MoE + SSD-стриминг; имеет смысл тестить после базового стека именно для длинного контекста (`64K–128K+`) или MoE >48 GB |
| 2026-12-20 | Держать `iogpu.wired_limit_mb = 0` для baseline | Сначала снимаем честные замеры на стоковых настройках macOS, затем при необходимости сравниваем с тюнингом |
| 2026-12-20 | Для `Qwen4-35B-A3B-UD-Q4_K_XL` использовать `-c 32768 -fa on -ctk q8_0 -ctv q8_0` (+ `--no-mmproj` для текста) | Веса занимают `33.74 GiB` из `37.4 GiB` лимита Metal; без сжатия KV и ограничения контекста происходит OOM |
| 2026-12-20 | Хранить сырые артефакты прогонов в `benchmarks/artifacts/YYYY-MM-DD-<topic>/` | Чтобы каждый эксперимент был полностью проверяем и воспроизводим без потери сырых данных из терминала |
| 2026-12-20 | Оставить `-ctk q8_0 -ctv q8_0` основным пресетом KV-кэша для `Qwen4-35B-A3B` | На `32K` быстрее `f16` по генерации на +9.7% (`54.2` vs `49.4 t/s`), экономит ~43–46% памяти контекста (открывает безопасный `64K–128K`), даёт 100% точность на 31K passkey/NIAH и быстрее `q4_0` на полном prefill |
| 2026-12-20 | Использовать `configs/bench-http-api.py` (`--suite standard`) как единый кросс-движковый тест HTTP API | 0 зависимостей, строгий loopback-guard, точный SSE-замер (`reasoning_content` + `content`), тест prefix cache `16K` и авто-проверка сокетов через `lsof -a` |
| 2026-12-20 | Тестировать `Qwen4-35B-A3B` в `MLX` через `mlx-community/Qwen4-35B-A3B-4bit-text` и PR `#2140` с обязательным перепрогоном после релиза | Текстовая 4-bit модель не требует `trust_remote_code` и сопоставима с `--no-mmproj`; в `mlx-lm 0.32.2` ещё нет `qwen4_moe`, поэтому результаты помечены как pre-release и поставлен follow-up на релиз |
| 2026-12-20 | Зафиксировать `configs/eval-quality-suite.py` (16 автопроверяемых задач) базовым офлайн-фильтром качества | Подтверждён паритет `UD-Q4_K_XL` vs `MLX 4bit-text` (оба 15/16 = 93.8%, 6/6 кодинг); раннер без зависимостей применим к любым будущим моделям и квантам |
| 2026-12-20 | Принять трёхдвижковый стек по задачам: `Strata` (скорость и `128K` на `Qwen4`), `MLX` (быстрые MLX-модели без перепаковки), `llama.cpp` (универсальный релизный GGUF-стандарт) | `Strata` с `--mmap-experts --expert-cache 64 --ple-io direct --kv int8` + `STRATA_CACHE_MESSAGE_BOUNDARY=1` обошла оба движка на `Qwen4-35B-A3B` (`1 855 t/s` prefill, `64–72 t/s` decode, `66K` @ `1 760 / 64.3 t/s` с `9.1 GiB` свободной VRAM); `llama.cpp` и `MLX` остаются универсальными для моделей без кастомной геометрии `Strata` |
| 2026-12-20 | Зафиксировать `opencode` (`v2.6.4`) и `pi` (`v1.5.2`) как дефолтные харнессы для агентских бенчмарков | Оба CLI-агента уже установлены локально, работают с локальным OpenAI/Anthropic API и позволяют честно сравнивать связки «модель × бекенд × агент» на реальных задачах с tool-calling и prefix cache |
