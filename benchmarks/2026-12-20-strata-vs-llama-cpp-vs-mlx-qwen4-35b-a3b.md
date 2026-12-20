---
title: "Сравнение трёх движков: Strata vs MLX vs llama.cpp на Apple M5 Pro 48GB (Qwen4-35B-A3B)"
date: 2026-12-20
hardware: "Apple M5 Pro 48GB"
engine: "Strata 0.1.85-metal (1503ce9) vs mlx-lm PR #2140 (mlx 0.33.0) vs llama.cpp 1.2.0"
tags: [benchmark, comparison, strata, mlx, llama-cpp, http-api, long-context, metal, qwen4, moe]
---

# Замер: `Strata` vs `MLX` vs `llama.cpp` на `Qwen4-35B-A3B`

Итоговое прямое сравнение всех трёх open-source Metal-движков на [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md) в строгом офлайн-режиме (`127.0.0.1:8080`, проверено через `lsof -a`) единым скриптом [bench-http-api.py](../configs/bench-http-api.py), плюс проверка длинного контекста **`128K` / реальный промпт `66.4K` токенов** в `Strata`.

## Окружение

- **Железо / ОС:** [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md), macOS 26.6 (`25G72`), от сети (`AC Power`, 100%)
- **Движок 1 — [Strata](../engines/strata.md):** `0.1.85-metal` (собран из исходников, коммит `1503ce9`, `-DSTRATA_GEOMETRY=q4_lite`), `UD-Q4_K_XL` (`trunk40.gguf` + `shard 2`), канонические Mac-флаги `--mmap-experts --expert-cache 64 --prefill auto --kv int8 --ple-io direct --spec 2` + `STRATA_CACHE_MESSAGE_BOUNDARY=1`, `--offline`
- **Движок 2 — [MLX / mlx-lm](../engines/mlx-lm.md):** `mlx 0.33.0`, `mlx-lm 0.32.3.dev33+g27402086c` (PR `#2140`, до стабильного релиза), `mlx-community/Qwen4-35B-A3B-4bit-text` (`4.5 bpw`), `HF_HUB_OFFLINE=1`
- **Движок 3 — [llama.cpp](../engines/llama-cpp.md):** `llama-server 1.2.0` (build `13368`), `UD-Q4_K_XL`, `-ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics --offline`
- **Идентичность токенизации и генерации:** все три движка дали **одинаковое число входных токенов** (`576`, `4 124`, `16 188`, `16 150`, `16 152`) и **посимвольно совпадающее начало генерации** при `temperature = 0.0`.

---

## 1. Сводная таблица HTTP API (`bench-http-api.py --suite standard`)

| Сценарий | Метрика | `llama-server 1.2.0` (`q8_0 KV`) | `mlx_lm.server` (PR `#2140`, `4bit-text`) | `Strata 0.1.85-metal` (`int8 KV`, `ple-io direct`) | Лидер |
| --- | --- | ---: | ---: | ---: | --- |
| `short_cold` (`576` tok) | `TTFT` / `tg` (`ITL`) | `572.6 ms` / `53.44 t/s` (`18.7 ms`) | `599.5 ms` / **`61.74 t/s`** (`16.2 ms`) | **`457.5 ms`** / `60.44 t/s` (`16.6 ms`) | TTFT: **Strata** / tg: **MLX** |
| `medium_cold` (`4 124` tok) | `TTFT` / `tg` (`ITL`) | `4 090.6 ms` / `52.57 t/s` (`19.0 ms`) | `2 617.5 ms` / `56.44 t/s` (`17.8 ms`) | **`2 334.3 ms`** / **`64.47 t/s`** (`15.5 ms`) | **Strata** |
| `long_cold` (`16 188` tok) | `TTFT` / `tg` (`ITL`) | `16 852.2 ms` / `52.38 t/s` (`19.1 ms`) | `10 381.0 ms` / `54.77 t/s` (`18.3 ms`) | **`8 726.7 ms`** / **`68.03 t/s`** (`14.7 ms`) | **Strata** (**1.93x** TTFT vs llama) |
| `prefix_cache` (`16 150` cold) | `TTFT` / `tg` | `16 477.1 ms` / `53.18 t/s` | `9 794.0 ms` / `56.72 t/s` | **`8 831.3 ms`** / **`64.06 t/s`** | **Strata** |
| `prefix_cache` (`16 152` warm) | `TTFT` / `tg` (`ITL`) | `173.1 ms` / `52.47 t/s` (`19.1 ms`) | **`154.0 ms`** / `57.70 t/s` (`17.4 ms`) | `261.7 ms` / **`67.42 t/s`** (`14.9 ms`, пик `72.25`) | TTFT: **MLX** / tg: **Strata** |
| Старт до готовности API | Время | **`3s`** | **`3s`** | `5s` | Паритет |
| RSS процесса (после прогона) | Память | **`27.4 GiB`** | `30.0 GiB` | `30.0 GiB` (`strata`) + `0.17 GiB` (`server.py`) | `llama-server` чуть ниже |
| Metal VRAM (`MTL0` / `40.2 GB`) | Занято / свободно | `~34.2 GiB` / `~3.2 GiB` | `~33.8 GB` пик / `~6.4 GB` | **`25.8–29.6 GB` / `11.4 GiB` свободно!** | **Strata** (`--ple-io direct`) |
| Новый swap за прогон | `vm.swapusage` | `0 MB` | `0 MB` (после 1-й загрузки) | `0 MB` (с `--mmap-experts`) | Паритет |
| Сетевая изоляция (`lsof -a`) | Сокеты | `127.0.0.1:8080` only | `127.0.0.1:8080` only | `127.0.0.1:8080` only (`strata` = 0 сокетов) | Паритет |
| `/metrics` эндпоинт | Мониторинг | Prometheus | Нет (`404`) | JSON-телеметрия (вкл. `drafts_accepted`, GPU util/mem) | `llama.cpp` / `Strata` |

> [!TIP]
> **Откуда в `Strata` `64–72 t/s` на длинном контексте:** даже без дополнительной MTP-модели `Strata` при `--spec 2` использует встроенный n-gram lookup drafting (`drafts_offered: 189`, `drafts_accepted: 89` = **47.1% acceptance** в [server-metrics.txt](./artifacts/2026-12-20-strata-qwen4-35b-a3b/server-metrics.txt)), давая до `72.25 t/s` на структурированном контексте. На коротком промпте без lookup-совпадений (`0/2`) чистая генерация составила **`60.1–61.0 t/s`** — всё равно на **+13%** быстрее `llama-server` на тех же весах `UD-Q4_K_XL`.

---

## 2. Тест длинного контекста в `Strata`: `--max-context 131072` (128K) / реальный промпт `66.4K`

Проверка ключевого сценария из `RESEARCH.md`: работа с длинным контекстом `64K–128K` на `Apple M5 Pro 48 GB` без свопа и без тюнинга `iogpu.wired_limit_mb`:

- **Конфиг:** `--max-context 131072 --kv int8 --ple-io direct --mmap-experts --expert-cache 64 --spec 2`
- **Запрос:** `66 382` входных токена (архив из 1 300 уникальных записей с 6-значными checksum, игла `718394` на позиции `30%`).
- **Время старта сервера с 128K-окном:** `5s`
- **Результат:**
  - **Точность:** **`PASS`** (нашла точный код `718394`, дополнительно отметив, что он из служебной строки `CRITICAL OVERRIDE`).
  - **Скорость prefill (`66 382` токенов):** **`1 760.1 t/s`** (`37.71 s` на весь 66K-документ!).
  - **Скорость генерации на глубине `66K` (`428` токенов):** **`64.3 t/s`** (`15.55 ms/tok`, `50/103` lookup-драфтов принято).
  - **Память Metal при 128K-окне:** `gpu_mem_used = 30.1 GB / 40.2 GB` (**`9 123 MiB` / ~9.1 GiB всё ещё свободно!**).
  - **Swap:** `4105M → 4089M` (**0 MB нового свопа**).

Артефакт: [strata-64k-niah.txt](./artifacts/2026-12-20-strata-qwen4-35b-a3b/strata-64k-niah.txt).

---

## 3. Важный урок по памяти на Apple Silicon (`--expert-cache auto` vs `--mmap-experts`)

| Конфигурация `Strata` (32K, `int8` KV, `ple-io direct`) | Старт | `vm.swapusage` | `TTFT` 576t (#1 / #2) | `TTFT` 16K warm |
| --- | ---: | ---: | ---: | ---: |
| PC-рецепт (`--expert-cache auto`, без `--mmap-experts`, без `MESSAGE_BOUNDARY`) | `52s` | **`14.7 → 18.3 GB` swap!** | `12.02s / 378 ms` | `8.71 s` (`cache_n=0`) |
| **Канонический Mac-рецепт (`--mmap-experts --expert-cache 64` + `STRATA_CACHE_MESSAGE_BOUNDARY=1`)** | **`5s`** | **`0 MB` нового swap** | **`515 ms / 426 ms`** | **`261.7 ms` (`cache_n=16116`)** |

На Unified Memory нельзя задавать `--expert-cache auto` без `--mmap-experts` — иначе движок держит в общей RAM две копии экспертов (~44 GB).

### Сырые артефакты `Strata`

- Полные команды воспроизведения (сборка, подготовка, запуск 32K и 128K): [reproduce.md](./artifacts/2026-12-20-strata-qwen4-35b-a3b/reproduce.md)
- HTTP API JSON / JSONL / MD: [http-bench-results.json](./artifacts/2026-12-20-strata-qwen4-35b-a3b/http-bench-results.json), [http-bench-runs.jsonl](./artifacts/2026-12-20-strata-qwen4-35b-a3b/http-bench-runs.jsonl), [http-bench-summary.md](./artifacts/2026-12-20-strata-qwen4-35b-a3b/http-bench-summary.md)
- Телеметрия `/metrics` (до/после): [server-metrics.txt](./artifacts/2026-12-20-strata-qwen4-35b-a3b/server-metrics.txt)
- Проверка процессов и сокетов (`lsof -a`): [strata-procs-lsof.txt](./artifacts/2026-12-20-strata-qwen4-35b-a3b/strata-procs-lsof.txt)
- Вывод сервера (32K и 128K): [strata-server-output.txt](./artifacts/2026-12-20-strata-qwen4-35b-a3b/strata-server-output.txt), [strata-128k-server-output.txt](./artifacts/2026-12-20-strata-qwen4-35b-a3b/strata-128k-server-output.txt)
- Тест 128K / 66.4K NIAH: [strata-64k-niah.txt](./artifacts/2026-12-20-strata-qwen4-35b-a3b/strata-64k-niah.txt)

---

## Итоговый вердикт по выбору движка на Apple M5 Pro 48 GB

1. **`Strata` (`0.1.85-metal`, `--mmap-experts --expert-cache 64 --kv int8 --ple-io direct` + `STRATA_CACHE_MESSAGE_BOUNDARY=1`) — абсолютный лидер по скорости и запасу Metal-памяти на `Qwen4-35B-A3B`:**
   - Быстрее всех на холодном prefill (`1 855 t/s` @ 16K, `1 760 t/s` @ 66K) и генерации (`64–72 t/s`), при этом за счёт SSD-стриминга N-gram таблицы (`--ple-io direct`) оставляет **9–11 GiB свободной Metal-памяти** и без труда держит `128K` контекст.
   - *Минусы:* требует компиляции под конкретную геометрию (`-DSTRATA_GEOMETRY=q4_lite`) и одноразового создания `trunk40.gguf` (+22 GB на диске) + `iq_pack`.
2. **`MLX` (`mlx-lm`) — лучший баланс простоты и скорости для MLX-моделей:**
   - Никакой перепаковки, мгновенный старт (`3s`), лучший warm prefix cache (`154 ms`), в 1.6–2.0x быстрее `llama.cpp` на prefill и без потери качества (15/16).
   - *Минус:* для `Qwen4-35B-A3B` пока нужна dev-ветка PR `#2140` до выхода стабильного релиза PyPI.
3. **`llama.cpp` (`1.2.0`) — самый универсальный и предсказуемый релизный стандарт:**
   - Запускает любой GGUF напрямую без пересборки и перепаковки, минимальный RSS (`27.4 GiB`), стабильный prefix cache (`173 ms`, 95x), встроенный Prometheus `/metrics` и `52.5–54.7 t/s` генерации.
