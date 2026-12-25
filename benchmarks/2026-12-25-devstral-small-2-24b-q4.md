---
title: "Devstral Small 2 24B (UD-Q4_K_XL) на Apple M5 Pro (48 GB)"
date: 2026-12-25
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
engine: "llama.cpp 1.2.0 (build 13368)"
model: "unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF (UD-Q4_K_XL)"
tags: [benchmark, devstral, mistral3, dense, llama-cpp, agents, eval]
---

# `Devstral Small 2 24B` (`UD-Q4_K_XL`) на Apple M5 Pro (48 GB)

Контрольный тест специализированной **dense 23.6B** модели для кодинга и агентов (`Apache 2.0`, без drafter) в `llama.cpp 1.2.0` (`-c 65536 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj`).

- **Карточка модели:** [models/devstral-small-2-24b.md](../models/devstral-small-2-24b.md)
- **Артефакты и инструкция воспроизведения:** [benchmarks/artifacts/2026-12-25-devstral-small-2-24b-q4/](./artifacts/2026-12-25-devstral-small-2-24b-q4/) ([reproduce.md](./artifacts/2026-12-25-devstral-small-2-24b-q4/reproduce.md))
- **Проверка сети (`lsof -a`):** исключительно `TCP 127.0.0.1:8080 (LISTEN)`.

---

## 1. `llama-bench` baseline (`q8_0 KV`, `-fa 1 -ngl 99 -r 2`)

| Тест | Скорость (`t/s`) |
| --- | ---: |
| `pp512` | `471.47 ± 2.21` |
| `pp4096` | `450.29 ± 0.45` |
| `tg128` | `18.90 ± 0.01` |
| `pp512 @ d16384` | `315.40 ± 1.05` |
| `pp4096 @ d16384` | `305.63 ± 0.39` |
| `tg128 @ d16384` | `16.27 ± 0.18` |

---

## 2. HTTP API (`bench-http-api.py --suite standard`, `-c 65536`)

| Сценарий | Prompt tok | TTFT (ms) | Eff. `pp` (t/s) | Gen `tg` (t/s) | ITL (ms) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `short_cold_~512t` | `579` | `1 420.3 ± 104.4` | `409.1` | **`18.33 ± 0.08`** | `54.5` |
| `medium_cold_~4k` | `4 317` | `10 545.9 ± 111.6` | `409.4` | `17.70 ± 0.12` | `56.5` |
| `long_cold_~16k` | `17 033` | `49 579.8 ± 29.4` | `343.5` | `15.79 ± 0.04` | `63.3` |
| `prefix_cache_~16k` warm | `17 000` | **`395.5 ± 0.8`** (`125.8×`) | `42 983.9` | `15.66` | `63.9` |

- **RSS (before / after):** `19 465.6 MiB` → `23 707.4 MiB` (`19.0–23.2 GiB`)
- **Swap Δ:** `-16.0 MB` (без нового свопа)

---

## 3. `Eval Suite v1` (`16` задач, `max_tokens=3072`)

- **Итог:** **`11 / 16 (68.8%)`**
  - `coding`: `5 / 6` (не прошёл `code_topo_sort`)
  - `ifeval`: `3 / 4` (`ifeval_russian_constraints`: `102` слова вместо `45..95`)
  - `math_logic`: `2 / 4` (`math_combinatorics` → `length`, ошибка в `logic_constraints`)
  - `extraction`: `1 / 2` (в `extract_config_diff` пропустил `verbose` в `removed_in_b`)

---

## 4. `Agent Suite v1` (`pi`, `6` задач, `timeout=240s`)

| Задача | Статус | Wall (s) | Turns | Tools | Errs | `in / out` tok | Swap Δ |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `fix_bug_pytest` | PASS | `22.26` | `5` | `5` | `1` | `2 184 / 282` | `-32.0 MB` |
| `multifile_refactor` | PASS | `39.96` | `17` | `18` | `4` | `1 783 / 596` | `-8.0 MB` |
| `log_analysis_cli` | PASS | `66.68` | `6` | `5` | `0` | `10 674 / 587` | `0.0 MB` |
| `implement_from_spec` | PASS *(timeout)* | **`240.01`** | `19` | `19` | **`5`** | `3 431 / 3 241` | `-24.0 MB` |
| `git_history_fix` | PASS | `86.30` | `13` | `12` | `2` | `1 674 / 1 415` | `0.0 MB` |
| `json_schema_migration` | PASS | `49.19` | `4` | `13` | `0` | `1 182 / 807` | `0.0 MB` |
| **ИТОГО** | **`6 / 6 (100%)`** | **`504.40s`** | **`64`** | **`72`** | **`12`** | `20 928 / 6 928` | **`≤ 0.0 MB`** |

---

## 5. Ключевые выводы

1. **Проигрывает MoE по всем практическим осям на 48 GB:** `15.8–18.3 t/s` без drafter (`4.1–4.7×` медленнее `gpt-oss-20b` и `3.0–3.5×` медленнее `Qwen4-35B-A3B`), cold `16K` prefill занимает **`49.6s`** (против `8.8s` у `gpt-oss-20b` и `8.7–16.9s` у `Qwen4`).
2. **Очень лаконичная:** на `Agent Suite v1` потратила всего **`6 928` output tokens** (всё-таки хорошо заточена под агентские циклы и уложилась в `6/6` даже при `16–18 t/s`).
3. **Слабее на строгих ограничениях (`Eval Suite v1`: `11/16`)**, особенно на русском и логических ограничениях, и допускает `12 / 72` ошибок инструментов в `pi`.
4. **Итог:** без спекулятивного декодирования для ежедневной работы на M5 Pro 48 GB **не рекомендую** — `Qwen4-35B-A3B` и `gpt-oss-20b MXFP4` быстрее, точнее (`15/16`) и экономнее по памяти.
