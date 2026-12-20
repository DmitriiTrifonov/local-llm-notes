---
title: "Сравнение llama.cpp vs MLX (mlx-lm) на Apple M5 Pro 48GB (Qwen4-35B-A3B)"
date: 2026-12-20
hardware: "Apple M5 Pro 48GB"
engine: "llama.cpp 1.2.0 vs mlx-lm 0.32.3.dev33+g27402086c (PR #2140) / mlx 0.33.0"
tags: [benchmark, comparison, llama-cpp, mlx, mlx-lm, http-api, metal, qwen4, moe]
---

# Замер: `llama.cpp` vs `MLX` (`mlx-lm`) на `Qwen4-35B-A3B`

Прямое офлайн-сравнение двух open-source Metal-движков на [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md) на одной и той же модели `Qwen4-35B-A3B` (35B MoE / 3B активных + 20B N-gram таблица) на двух уровнях:
1. Микро-бенчмарки (`llama-bench` vs `mlx_lm.benchmark`).
2. Единый end-to-end HTTP API тест [bench-http-api.py](../configs/bench-http-api.py) (`llama-server` vs `mlx_lm.server`, `--suite standard`, строго `127.0.0.1`).

> [!WARNING]
> **Статус версии `mlx-lm` (требуется повторный замер после релиза):** на `2026-12-20` поддержка `qwen4_moe` ещё не вошла в стабильный PyPI-релиз `mlx-lm 0.32.2`. Замер `MLX` выполнен на ветке официального PR [`ml-explore/mlx-lm#2140`](https://github.com/ml-explore/mlx-lm/pull/2140) (`mlx-lm 0.32.3.dev33+g27402086c`, коммит `27402086c3bb87b3cdcf0a1a88ea14c33b017854`) с нативным `mlx 0.33.0` (`macosx_26_0_arm64`). К этому сравнению **необходимо вернуться повторно** после выхода стабильного релиза `mlx-lm` с официальной поддержкой `qwen4_moe`.

## Окружение и сопоставимость весов

- **Железо:** [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md) (`applegpu_g17s`, `MTLGPUFamilyMetal4`, `recommendedMaxWorkingSetSize = 40200.90 MB`)
- **ОС / Питание:** macOS 26.6 (Build `25G72`), от сети (`AC Power`, 100%)
- **Стек 1 — [llama.cpp](../engines/llama-cpp.md):** `1.2.0` (build `13368`, `ggml 1.3.0`), `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (`33.74 GiB` в памяти, динамический mixed 4-bit ~4.9 bpw, `--no-mmproj`, `-fa on -ctk q8_0 -ctv q8_0 -c 32768 -np 1 --offline`)
- **Стек 2 — [MLX / mlx-lm](../engines/mlx-lm.md):** `mlx 0.33.0`, `mlx-lm 0.32.3.dev33+g27402086c` (PR `#2140`), `mlx-community/Qwen4-35B-A3B-4bit-text` (`~31.2 GB` / `~29.1 GiB` на диске, 4-bit affine g64, 4.5 bpw, text-only без vision/MTP, без `trust_remote_code`, `HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1`)
- **Токенизация и вывод:** в HTTP-тесте оба движка дали **идентичное число токенов** во всех сценариях (`576`, `4 124`, `16 188`, `16 150`, `16 152`) и посимвольно совпадающее начало генерации при `temperature = 0.0`.
- **Проверка сети (`lsof -a -i -P -n -p <PID>`):** оба сервера слушали исключительно `127.0.0.1:8080`, **0 внешних соединений** ([llama lsof](./artifacts/2026-12-20-llama-server-http-api-baseline/server-lsof.txt), [mlx lsof](./artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/server-lsof.txt)).

---

## 1. Микро-бенчмарки: `llama-bench` vs `mlx_lm.benchmark`

| Режим / глубина | `llama-bench` (`UD-Q4_K_XL`, `q8_0 KV`) | `mlx_lm.benchmark` (`4bit-text`, PR `#2140`) | Разница (`MLX` vs `llama.cpp`) |
| --- | ---: | ---: | ---: |
| `pp` @ `512` tok | `1155.90 ± 9.76 t/s` | **`1464.07 t/s`** | **+26.7%** |
| `pp` @ `2048` tok | `1177.94 ± 3.55 t/s` | **`1912.78 t/s`** | **+62.4%** |
| `pp` @ `4096` tok | `968.32 t/s`* (`pp2048 @ d4096`) | **`1996.71 t/s`** (полный 4K prefill) | **~2.06x** |
| `pp` @ `16384` tok | `929.86 t/s`* (`pp2048 @ d16384`) | **`1919.15 t/s`** (полный 16K prefill) | **~2.06x** |
| `pp` @ `32768` tok | `917.97 t/s`* (`pp2048 @ d32768`) | **`1824.20 t/s`** (полный 32K prefill) | **~1.99x** |
| `tg128` (короткий: `d=0` / `p=512`) | `57.57 ± 0.43 t/s` | **`62.53 t/s`** (до `66.7 t/s`) | **+8.6%** |
| `tg128` @ `4096` tok | `55.05 ± 1.40 t/s` | **`62.96 t/s`** | **+14.4%** |
| `tg128` @ `16384` tok | `54.70 ± 0.35 t/s` (baseline) | **`61.96 t/s`** | **+13.3%** |
| `tg128` @ `32768` tok | `54.20 ± 0.57 t/s` (`q8_0`) / `49.39 t/s` (`f16`) | **`60.41 t/s`** | **+11.5%** vs `q8_0` / **+22.3%** vs `f16` |
| Пик памяти (`MLX`) | `~34.2 GiB` (`MTL0 + Host`, `0 MB` swap) | `32.30 GB` (`512`) → `34.46 GB` (`32K`) | Сопоставимо (~34 GB) |

*\*Примечание: `llama-bench` меряет инкрементальный prefill `pp2048` поверх уже заполненного контекста `d`, тогда как `mlx_lm.benchmark` меряет полный prefill всех `p` токенов. Для абсолютно честного сравнения полного prefill см. HTTP API таблицу ниже (в том числе `long_cold_~16k`).*

---

## 2. Единый HTTP API бенчмарк: `llama-server` vs `mlx_lm.server`

Оба сервера прогнаны одним и тем же скриптом [bench-http-api.py](../configs/bench-http-api.py) (`--suite standard --runs 3 --max-tokens 128 --temperature 0.0`).

| Сценарий | Фаза | Prompt tok | `llama-server` TTFT | `mlx_lm.server` TTFT | Ускорение TTFT (`MLX`) | `llama-server` `tg` (`ITL`) | `mlx_lm.server` `tg` (`ITL`) | Прирост `tg` (`MLX`) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `short_cold_~512t` | cold | `576` | **`572.6 ± 4.5 ms`** | `599.5 ± 130.9 ms` | `-4.5%` (~паритет) | `53.44 t/s` (`18.7 ms`) | **`61.74 t/s`** (`16.2 ms`) | **+15.5%** |
| `medium_cold_~4k` | cold | `4 124` | `4 090.6 ± 7.7 ms` | **`2 617.5 ± 142.0 ms`** | **1.56x быстрее** | `52.57 t/s` (`19.0 ms`) | **`56.44 t/s`** (`17.8 ms`) | **+7.4%** |
| `long_cold_~16k` | cold | `16 188` | `16 852.2 ± 266.2 ms` | **`10 381.0 ± 104.5 ms`** | **1.62x быстрее** | `52.38 t/s` (`19.1 ms`) | **`54.77 t/s`** (`18.3 ms`) | **+4.6%** |
| `prefix_cache_~16k` | cold | `16 150` | `16 477.1 ms` | **`9 794.0 ms`** | **1.68x быстрее** | `53.18 t/s` (`18.8 ms`) | **`56.72 t/s`** (`17.6 ms`) | **+6.7%** |
| `prefix_cache_~16k` | **warm** | `16 152` | `173.1 ± 17.5 ms` | **`154.0 ± 6.7 ms`** | **1.12x быстрее** | `52.47 t/s` (`19.1 ms`) | **`57.70 t/s`** (`17.4 ms`) | **+10.0%** |

### Память, старт и кэш в HTTP-тесте

| Показатель | `llama-server 1.2.0` | `mlx_lm.server` (PR `#2140`) |
| --- | --- | --- |
| Время старта до готовности API | `3s` (`/health`) | `3s` (`/v1/models`) |
| RSS процесса (до / после) | `24 301 MiB` / **`27 437 MiB`** | `19 912 MiB` / `30 006 MiB` |
| Поведение `vm.swapusage` | `0 MB` нового свопа (стабильно) | При первой загрузке MLX macOS вытеснила ~1.5 GB фоновых страниц в swap (`1.9 → 3.4 GB`), далее `0 MB` нового свопа на всём прогоне |
| Prefix Cache (`16K` cold → warm) | `16.48 s` → `173.1 ms` (**95.2x**) | `9.79 s` → **`154.0 ms`** (**63.6x**, кэш 10 seqs = `3.55 GB`) |
| `/metrics` (Prometheus) | Есть (`--metrics`) | Нет (`404`) |

### Сырые артефакты

- **MLX:**
  - [mlx-lm-benchmark.txt](./artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/mlx-lm-benchmark.txt)
  - [http-bench-results.json](./artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/http-bench-results.json)
  - [http-bench-runs.jsonl](./artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/http-bench-runs.jsonl)
  - [http-bench-summary.md](./artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/http-bench-summary.md)
  - [server-lsof.txt](./artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/server-lsof.txt)
  - [mlx-lm-server-output.txt](./artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b/mlx-lm-server-output.txt)
- **llama.cpp (базовые для сравнения):**
  - [2026-12-20-llama-cpp-kv-cache-and-passkey.md](./2026-12-20-llama-cpp-kv-cache-and-passkey.md)
  - [2026-12-20-llama-server-http-api-baseline.md](./2026-12-20-llama-server-http-api-baseline.md)

---

## Команды замера

```bash
# Микро-бенчмарк MLX (офлайн)
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/mlx_lm.benchmark \
  --model mlx-community/Qwen4-35B-A3B-4bit-text -p 16384 -g 128 -n 3

# HTTP-сервер MLX + единый бенчмарк (офлайн)
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 ~/.venvs/mlx-lm/bin/mlx_lm.server \
  --model mlx-community/Qwen4-35B-A3B-4bit-text --host 127.0.0.1 --port 8080 --log-level INFO

python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --engine-label "mlx_lm.server 0.32.3.dev33+g27402086c (PR #2140, mlx 0.33.0, 4bit-text)" \
  --suite standard --runs 3 --max-tokens 128 --temperature 0.0 \
  --server-pid <PID> --out-dir benchmarks/artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b
```

## Выводы

- **`MLX` (`mlx 0.33.0`) уверенно быстрее `llama.cpp` на Apple M5 Pro по скорости:**
  - **Prefill (главное преимущество):** на `4K–32K` токенов `MLX` обрабатывает промпты в **1.6–2.0 раза быстрее** (`~1 824–1 997 t/s` в `mlx_lm.benchmark`, `10.4 s` против `16.9 s` на холодном `16K` HTTP-запросе).
  - **Генерация:** `MLX` быстрее на **+5–15%** (`60.4–63.0 t/s` в `mlx_lm.benchmark`, `54.8–61.7 t/s` по HTTP против `52.4–53.4 t/s` у `llama-server`). Часть этого выигрыша (~5–8%) объясняется чуть более лёгким квантом (`4.5 bpw` у `4bit-text` против `~4.9 bpw` у `UD-Q4_K_XL`), но сам движок и Metal 4-ядра `MLX 0.33.0` явно быстрее.
  - **Prefix Cache работает из коробки в обоих серверах:** на `16K` прогретый `TTFT` равен **`154 ms`** у `mlx_lm.server` и **`173 ms`** у `llama-server` — оба идеальны для агентских/IDE-сценариев.
- **Сильные стороны `llama.cpp` остаются весомыми:**
  - Стабильный релиз без экспериментальных PR-веток, предсказуемая память (`mmap`, `-c`, `-np 1`, `-ctk/-ctv q8_0`, на `~2.6 GiB` ниже RSS после длинной серии запросов), встроенный Prometheus `/metrics` и богатая экосистема тонких квантов (`UD-Q4_K_XL`, `IQ4_XS` и др.).
- **План возврата:** как только `ml-explore/mlx-lm#2140` (поддержка `qwen4_moe`) попадёт в официальный релиз PyPI `mlx-lm`, обновить `~/.venvs/mlx-lm` до релиза и повторить прогон `mlx_lm.benchmark` + `bench-http-api.py` (плюс при желании проверить качество `4bit-text` vs `UD-Q4_K_XL` на eval-наборе).
