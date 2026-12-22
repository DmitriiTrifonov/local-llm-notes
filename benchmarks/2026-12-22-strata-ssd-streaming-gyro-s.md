---
title: "SSD-стриминг Strata (>48 GB): Qwen3.8-Flash-Next Gyro-S"
date: 2026-12-22
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
engine: "Strata 0.1.85-metal (commit 1503ce9, flash_next)"
tags: [benchmark, strata, ssd-streaming, qwen38, gyro, eval, agent]
---

# Замер: SSD-стриминг `Strata` на модели >48 GB (`Qwen3.8-Flash-Next Gyro-S`)

## Окружение

- **Железо:** Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory (`MTL0 = 38 338 MiB`)
- **Движок:** `Strata 0.1.85-metal` (коммит `1503ce9`, бинарник `build-metal-flash-next/strata`, геометрия `flash_next`)
- **Модель:** `agentionai/Qwen3.8-Flash-Next-Gyro-GGUF` (`Qwen3.8-Flash-Next-Gyro-S-TQ1_0.gguf`, `58.5 GB` + `1.5 GB` pack)
- **Режим:** `STRATA_METAL_STREAM=1`, `STRATA_METAL_PROMPT_CHUNK=1024`, `STRATA_CACHE_MESSAGE_BOUNDARY=1`, `--prefill auto --max-context 32768 --kv int8 --ple-io direct` (без `--spec 2` и без `--expert-cache 64`)
- **Свободно на диске после загрузки:** **`263 GiB`**

## 1. HTTP API (`configs/bench-http-api.py --suite standard`)

| Сценарий | Фаза | Prompt tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `short_cold_~512t` | cold | 601 | `1 010.8` | `594.7` | **`31.41`** | `31.9` |
| `medium_cold_~4k` | cold | 4 149 | `5 846.7` | `709.6` | **`33.06`** | `30.3` |
| `long_cold_~16k` | cold | 16 213 | `22 770.4` | **`712.0`** | **`33.37`** | `30.0` |
| `prefix_cache_~16k` | cold → warm | 16 175 → 16 178 | `22 878.9 → 612.1` (**`37.38×`**) | — | **`35.45`** | `28.2` |

- **Swap:** `0.0 MB` нового (`used = 1888.56M` до и после).
- **Грабли:** первый запуск с `--spec 2` без скачанного MTP-файла упал в `SIGSEGV`; после удаления `--spec 2` и `--expert-cache 64` (авто-arena `STRATA_METAL_STREAM=1`) старт занял **`7s`** и все запросы прошли без единого сбоя.

## 2. Качество (`Eval Suite v1`, 16 задач, `max_tokens=4096`)

| Категория | Пройдено | Всего | Точность |
| --- | ---: | ---: | ---: |
| `coding` | 5 | 6 | 83.3% |
| `ifeval` | 3 | 4 | 75.0% |
| `math_logic` | 3 | 4 | 75.0% |
| `extraction` | 2 | 2 | 100.0% |
| **Итого** | **13** | **16** | **81.2%** |

Все 16 задач завершились с **`finish=stop`** (0 обрезок на `4096` tok). 3 фейла: `code_expr_eval` (`UnboundLocalError`), `ifeval_russian_constraints` (пропуск `'Flash Attention'`), `math_combinatorics` (`66` вместо `67`).

## 3. Агентский бенчмарк (`Agent Suite v1`, `pi v1.5.2`, timeout `240s`)

| Задача | Статус | Wall (s) | Turns | Tools | Errs | Swap delta |
| --- | :---: | ---: | ---: | ---: | ---: | ---: |
| `fix_bug_pytest` | PASS | 29.82 | 7 | 7 | 0 | `0.0 MB` |
| `multifile_refactor` | PASS | 75.22 | 11 | 10 | 0 | `0.0 MB` |
| `log_analysis_cli` | PASS | 80.61 | 7 | 6 | 0 | `0.0 MB` |
| `implement_from_spec` | PASS | 162.47 | 15 | 15 | 2 | `-40.0 MB` |
| `git_history_fix` | PASS | 55.62 | 7 | 6 | 0 | `0.0 MB` |
| `json_schema_migration` | PASS | 48.99 | 6 | 5 | 0 | `0.0 MB` |
| **Итого** | **6/6 (100.0%)** | **`452.73s`** | **53** | **49** | **2** | **`≤ 0`** |

## Выводы

1. **SSD-стриминг `Strata` на Apple M5 Pro 48 GB реально работает и практичен:** 58.5-гигабайтная `Qwen3.8-Flash-Next Gyro-S` выдаёт **`31–35 t/s`** decode и **`710–712 t/s`** prefill на `4K–16K` с **`0 MB` нового свопа**.
2. **В агентском цикле `pi` обходит dense 30B/31B:** **`6/6` за `452.73s`** (`2` errs) быстрее `Muse-Glimmer-1.5-30B + DFlash-2` (`486.98s`) и `Gemma 4 31B-it + MTP` (`502.30s`).
3. **По общему качеству и скорости всё равно уступает резидентной `Qwen4-35B-A3B` (`Strata`: `137.24s`, `64–68 t/s`, `15/16`).**

## Артефакты и воспроизведение

- [reproduce.md](./artifacts/2026-12-22-strata-gyro-s/reproduce.md)
- [`artifacts/2026-12-22-strata-gyro-s/`](./artifacts/2026-12-22-strata-gyro-s/)
