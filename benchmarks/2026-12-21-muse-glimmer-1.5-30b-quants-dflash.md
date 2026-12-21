---
title: "Muse-Glimmer-1.5-30B: сравнение квантов (INT4-Q4_K, UD-Q4_K_XL, UD-Q6_K_XL) и DFlash-2"
date: 2026-12-21
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
engine: "llama.cpp 1.2.0 (build 13368, commit 7b923e60a)"
tags: [benchmark, muse-glimmer, llama-cpp, dflash2, quantization, agents]
---

# Замер: `meta-models/Muse-Glimmer-1.5-30B` — кванты GGUF и DFlash-2

## Окружение

- **Железо:** Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory (`recommendedMaxWorkingSetSize = 40 200.90 MB` / `38 338 MiB`).
- **Движок:** `llama.cpp 1.2.0` (build `13368`, commit `7b923e60a`), строго офлайн (`--offline --host 127.0.0.1 --port 8080`).
- **Флаги сервера:** `-ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --metrics`. Для спекуляции: `--model-draft dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf --spec-type draft-dflash2 --spec-draft-n-max 15 -ngld 999`.
- **Особенности совместимости:** `llama-server 1.2.0` нативно поддерживает `muse_glimmer` и **автоматически активирует `draft-dflash2`** (даже при `--spec-type draft-dflash`). Флаг `--cache-type-k-swa` (PR `#35154`) в `1.2.0` ещё отсутствует — использован единый `-ctk q8_0 -ctv q8_0`.
- **Сырые артефакты и воспроизведение:** [artifacts/2026-12-21-muse-glimmer-1.5-30b/](./artifacts/2026-12-21-muse-glimmer-1.5-30b/) ([reproduce.md](./artifacts/2026-12-21-muse-glimmer-1.5-30b/reproduce.md)).

---

## 1. Микро-бенчмарк `llama-bench` (без drafter, `-fa 1 -ctk f16 -ctv f16`)

`Muse-Glimmer-1.5-30B` — плотная модель (`27.85 B` текстовых параметров без `mmproj`). Без спекулятивного декодирования генерация строго упирается в полосу пропускания памяти:

| Квант | Размер в Metal | `pp512` (t/s) | `tg128` (t/s) | `pp512 @ 4K` (t/s) | `tg128 @ 4K` (t/s) | `pp512 @ 16K` (t/s) | `tg128 @ 16K` (t/s) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `meta-models INT4-Q4_K` | `14.60 GiB` | `355.59 ± 3.42` | **`16.01 ± 0.16`** | `338.06 ± 3.46` | `15.34 ± 0.14` | **`298.90 ± 1.23`** | `14.59 ± 0.06` |
| `unsloth UD-Q4_K_XL` | `14.60 GiB` | `329.71 ± 19.25` | `15.85 ± 0.19` | `322.09 ± 5.68` | **`15.57 ± 0.28`** | `297.85 ± 0.31` | **`14.78 ± 0.45`** |
| `unsloth UD-Q6_K_XL` | `24.43 GiB` | **`376.38 ± 2.08`** | `9.92 ± 0.15` | `334.52 ± 11.18` | `9.77 ± 0.09` | `285.75 ± 5.00` | `9.39 ± 0.13` |

Сырые логи: [llama-bench-int4-q4k.txt](./artifacts/2026-12-21-muse-glimmer-1.5-30b/llama-bench-int4-q4k.txt), [llama-bench-ud-q4kxl.txt](./artifacts/2026-12-21-muse-glimmer-1.5-30b/llama-bench-ud-q4kxl.txt), [llama-bench-ud-q6kxl.txt](./artifacts/2026-12-21-muse-glimmer-1.5-30b/llama-bench-ud-q6kxl.txt).

---

## 2. HTTP API (`bench-http-api.py --suite quick`, эффект **DFlash-2**)

Официальный drafter `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf` (`1.9 GB`, 5 слоёв, `~2.8B`) **совместим со всеми тремя квантами**, включая `unsloth UD-Q4_K_XL` и `UD-Q6_K_XL`.

| Конфигурация (`-c 32768`, `q8_0 KV`, `temp=0.0`) | `short_cold_~512t` `TTFT` | `short_cold_~512t` `tg` | `medium_cold_~4k` `TTFT` | `medium_cold_~4k` `tg` | Server RSS | Swap Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `INT4-Q4_K` (без drafter) | `2 395 ms` | `15.50 ± 0.08 t/s` | `10 725 ms` | `15.47 ± 0.07 t/s` | `15.83 GiB` | `0.00M` |
| `INT4-Q4_K` + `draft-dflash` (`n=15`) | `2 426 ms` | **`52.44 ± 11.72 t/s`** | `10 839 ms` | `23.59 ± 1.29 t/s` | `18.08 GiB` | `0.00M` |
| `INT4-Q4_K` + `draft-dflash2` (`n=15`) | `2 417 ms` | `45.97 ± 2.09 t/s` | `10 839 ms` | `22.80 ± 0.83 t/s` | `18.10 GiB` | `0.00M` |
| `UD-Q4_K_XL` + `draft-dflash2` (`n=15`) | `2 532 ms` | `44.86 ± 0.71 t/s` | `11 109 ms` | **`25.46 ± 2.00 t/s`** | `17.91 GiB` | `0.00M` |
| **`UD-Q6_K_XL` + `draft-dflash2` (`n=15`)** | `2 612 ms` | `41.69 ± 7.20 t/s` | `10 981 ms` | `23.27 ± 0.01 t/s` | `27.90 GiB` | `0.00M` |

**Главный инсайт:** без drafter `UD-Q6_K_XL` (`9.92 t/s`) в `1.6×` медленнее 4-битного кванта (`16.01 t/s`), но с **DFlash-2** ускоряется в **2.35–4.7×** (до `46.78 t/s` на пике) и **практически догоняет 4-битные кванты**, потому что параллельная проверка 6–10 токенов упирается уже не в полосу пропускания памяти, а в compute.

Накладные расходы на DFlash-2: **`+2.2 GiB` RSS** и **`~+1%` к `TTFT`**.

---

## 3. Качество (`Eval Suite v1`, 16 автопроверяемых задач, `max_tokens=4096`, `temp=0.0`)

| Модель / квант | Итог | `coding` | `ifeval` | `math_logic` | `extraction` | Out tok | Время | Ср. скорость |
| --- | :---: | :---: | :---: | :---: | :---: | ---: | ---: | ---: |
| `Muse-Glimmer-1.5-30B-INT4-Q4_K` + DFlash-2 | `14 / 16 (87.5%)` | `5/6` | `4/4` | `3/4` | `2/2` | `24 279` | `815.0s` | **`29.8 t/s`** |
| **`Muse-Glimmer-1.5-30B-UD-Q6_K_XL` + DFlash-2** | **`15 / 16 (93.8%)`** | **`6/6`** | **`4/4`** | `3/4` | **`2/2`** | `23 962` | `968.6s` | `24.7 t/s` |
| *Справочно:* `Qwen4-35B-A3B-UD-Q4_K_XL` (`llama-server`) | `15 / 16 (93.8%)` | `6/6` | `4/4` | `3/4` | `2/2` | — | `268s` | `54.5 t/s` |

- На `INT4-Q4_K` не прошла `code_expr_eval` (`UnboundLocalError: cannot access local variable 'idx'`) — **`UD-Q6_K_XL` полностью исправил эту ошибку**.
- На обоих квантах `math_combinatorics` упёрлась в `max_tokens=4096` (как и у `Qwen4-35B-A3B`).
- Реальный сквозной прирост от DFlash-2 на смешанном наборе (код, математика, русский текст, JSON):
  - `INT4-Q4_K`: `15.5 → 29.8 t/s` (**1.92×**; на структурированном выводе `41–52 t/s`).
  - `UD-Q6_K_XL`: `9.9 → 24.7 t/s` (**2.49×**; на структурированном выводе `37–41 t/s`).
- `UD-Q6_K_XL` оказался всего на **19% медленнее** `INT4-Q4_K` на полном eval при **+67% большем размере весов**.

Сырые отчёты: [eval-int4-q4k-dflash/](./artifacts/2026-12-21-muse-glimmer-1.5-30b/eval-int4-q4k-dflash/), [eval-ud-q6kxl-dflash/](./artifacts/2026-12-21-muse-glimmer-1.5-30b/eval-ud-q6kxl-dflash/).

---

## 4. Агентский бенчмарк (`Agent Suite v1`, `pi v1.5.2`, 6 задач, `timeout=240s`)

| Задача | Статус | `wall_s` | Ходы / Tools / Ошибки | Токены `in / out` | Cache read | `swap_d` |
| --- | :---: | ---: | :---: | ---: | ---: | ---: |
| `fix_bug_pytest` | **PASS** | `72.34s` | `8 / 8 / 0` | `3 212 / 1 389` | `22 971` | `0.0 MB` |
| `multifile_refactor` | **PASS** | `117.57s` | `11 / 15 / 0` | `3 734 / 2 408` | `39 788` | `0.0 MB` |
| `log_analysis_cli` | **PASS** | `82.98s` | `5 / 4 / 0` | `6 701 / 1 269` | `21 518` | `0.0 MB` |
| `implement_from_spec` | **PASS** | `94.39s` | `6 / 6 / 0` | `2 681 / 1 969` | `17 856` | `-24.0 MB` |
| `git_history_fix` | **PASS** | `47.79s` | `5 / 5 / 0` | `4 021 / 1 092` | `14 189` | `-8.0 MB` |
| `json_schema_migration` | **PASS** | `71.91s` | `5 / 4 / 0` | `3 779 / 1 387` | `13 436` | `+773.4 MB` |
| **ИТОГО (`UD-Q6_K_XL + DFlash-2`)** | **6 / 6 (100%)** | **`486.98s`** | **`40 / 42 / 0`** | `24 128 / 9 514` | **`129 758` (`84.3%`)** | `+773.4 MB` |
| *Справочно:* `Qwen4-35B-A3B` (`llama-server + pi`) | `6 / 6 (100%)` | `123.86s` | `32 / 33 / 3` | `9 671 / 5 564` | `67 153` (`87.4%`) | `0.0 MB` |
| *Справочно:* `Qwen4-35B-A3B` (`Strata + pi`) | `6 / 6 (100%)` | `137.24s` | `36 / 36 / 2` | `23 060 / 7 706` | `94 262` (`80.3%`) | `0.0 MB` |

Сырые данные: [agent-pi-ud-q6kxl-dflash/results.jsonl](./artifacts/2026-12-21-muse-glimmer-1.5-30b/agent-pi-ud-q6kxl-dflash/results.jsonl).

---

## Выводы

1. **DFlash-2 — обязательный флаг для `Muse-Glimmer-1.5-30B` на Apple Silicon.** Без него dense 30B даёт `9.9–16.0 t/s`; с ним — `23–52 t/s` (`2.0–4.7×`) при `+2.2 GiB` памяти и без потери качества.
2. **На 48 GB Unified Memory оптимальный квант — `UD-Q6_K_XL + DFlash-2`.** Он даёт `15/16` (`6/6` кодинг) в `Eval Suite v1` и `6/6` (`0` ошибок tool-calling!) в `Agent Suite v1`, отставая от 4-битного `INT4-Q4_K` всего на ~19%. Минус — `27.9 GiB` RSS оставляет меньше запаса под тяжёлые фоновые приложения (на последней задаче отмечен `swap_d = +773 MB`).
3. **Сравнение с `Qwen4-35B-A3B` (MoE):** `Muse-Glimmer-1.5-30B` сильнее по дисциплине tool-calling (`0` ошибок vs `2–3` у `Qwen4`), но в **3.5–3.9× медленнее** по wall-clock в агентском цикле (`487s` vs `124–137s`) из-за dense-архитектуры (`pp ~300–376 t/s` vs `~1 140–1 855 t/s` и `tg ~25 t/s` vs `~53–68 t/s`).
4. **Примечание по температуре:** для честного сравнения с `Qwen4` тесты шли при `temperature=0.0` (дефолт Meta — `temperature=1.0`, `top_p=0.95`, `top_k=64`, `reasoning_effort=xhigh`).
