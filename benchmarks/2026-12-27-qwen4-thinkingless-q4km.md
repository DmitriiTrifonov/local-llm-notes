---
title: "Qwen4-35B-A3B-Thinkingless (Q4_K_M) на llama.cpp 1.2.0"
date: 2026-12-27
tags: [benchmark, llama-cpp, qwen4, thinkingless, wsp, q4_k_m, eval, agents]
---

# Бенчмарк `Ash-Eriga/Qwen4-35B-A3B-Thinkingless-GGUF` (`Q4_K_M`)

Сравнение комьюнити WSP-модификации **`Qwen4-35B-A3B-Thinkingless-Q4_K_M`** (`33.07 GiB`) против базовой `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL` (`33.74 GiB`) на [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md).

- **Движок:** `llama.cpp 1.2.0` (`llama-server --offline --host 127.0.0.1 --port 8080 -ngl 99 -c 65536 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics`)
- **Артефакты и воспроизведение:** [artifacts/2026-12-27-qwen4-thinkingless-q4km/](./artifacts/2026-12-27-qwen4-thinkingless-q4km/) ([reproduce.md](./artifacts/2026-12-27-qwen4-thinkingless-q4km/reproduce.md))
- **Офлайн-проверка:** `lsof -nP -iTCP:8080 -sTCP:LISTEN -a` — строго `127.0.0.1:8080 (LISTEN)`.

## 1. HTTP API (`bench-http-api.py --suite standard`)

| Сценарий | Baseline `UD-Q4_K_XL` (`-c 32768`) | `Thinkingless Q4_K_M` (`-c 65536`) | Разница |
| --- | ---: | ---: | --- |
| `short_cold_~512t` `tg` | `53.44 ± 0.23 t/s` (`ITL 18.7 ms`) | **`64.83 ± 0.25 t/s`** (`ITL 15.4 ms`) | **+21.3%** |
| `medium_cold_~4k` `tg` | `52.57 ± 0.24 t/s` | **`62.42 ± 3.35 t/s`** | **+18.7%** |
| `long_cold_~16k` `tg` | `52.38 ± 1.70 t/s` | **`62.61 ± 1.37 t/s`** | **+19.5%** |
| `long_cold_~16k` `pp` | `960.71 t/s` (`TTFT 16.85s`) | **`991.92 t/s`** (`TTFT 16.33s`) | **+3.2%** |
| `prefix_cache_~16k` warm `TTFT` | `173.1 ms` (`95.17×`) | **`167.6 ms`** (`95.55×`) | паритет |
| Server RSS (before / after) | `24.3 / 27.4 GiB` | **`21.6 / 24.7 GiB`** | **−2.7 GiB** |
| Swap Δ | `≤ 0.0 MB` | **`0.0 MB`** | без свопа |

*(Ускорение decode и меньший RSS в фиксированном `max_tokens=128` тесте — преимущественно эффект более лёгкого кванта `Q4_K_M` против `UD-Q4_K_XL`.)*

Сырые данные: [http-bench-summary.md](./artifacts/2026-12-27-qwen4-thinkingless-q4km/http-api/http-bench-summary.md).

## 2. Качество (`Eval Suite v1`, 16 задач, `max_tokens=4096`)

| Модель | Итог | `coding` | `ifeval` | `math_logic` | `extraction` | Wall-clock |
| --- | :---: | :---: | :---: | :---: | :---: | ---: |
| Baseline `UD-Q4_K_XL` | **15/16 (93.8%)** | 6/6 | 4/4 | 3/4 | 2/2 | `4m 28s` |
| `Thinkingless Q4_K_M` | **15/16 (93.8%)** | **6/6** | **4/4** | 3/4 | **2/2** | **`3m 18s`** (−26%) |

Единственный FAIL — тот же `math_combinatorics` (`finish=length`, `out_tok=4096`).

Сырые данные: [eval-summary.md](./artifacts/2026-12-27-qwen4-thinkingless-q4km/eval-suite-v1/eval-summary.md).

## 3. Агентский тест (`Agent Suite v1`, `pi`, 6 задач)

| Задача | Baseline `UD-Q4_K_XL` (`s` / turns / errs / out) | `Thinkingless Q4_K_M` (`s` / turns / errs / out) |
| --- | ---: | ---: |
| `fix_bug_pytest` | `15.60s` / 7 / 0 / 597 | **`9.23s`** / 4 / 0 / 395 |
| `multifile_refactor` | `30.22s` / 8 / 1 / 1 411 | **`16.59s`** / 8 / 1 / 898 |
| `log_analysis_cli` | `12.20s` / 3 / 0 / 511 | **`9.71s`** / 3 / 0 / 500 |
| `implement_from_spec` | **`35.12s`** / 5 / 1 / 1 661 | `130.88s` / 20 / 6 / 7 974 (`+100.4 MB` swap) |
| `git_history_fix` | `19.89s` / 6 / 1 / 906 | **`17.39s`** / 5 / 0 / 876 |
| `json_schema_migration` | `10.83s` / 3 / 0 / 478 | **`9.46s`** / 3 / 0 / 459 |
| **ИТОГО** | **6/6**, **`123.86s`**, 32 turns, **3 errs**, 5 564 out | **6/6**, `193.26s`, 43 turns, 7 errs, 11 102 out |

Сырые данные: [summary.json](./artifacts/2026-12-27-qwen4-thinkingless-q4km/agent-suite-pi/summary.json).

## Вывод

- **Сильные стороны:** заметно быстрее базовой `UD-Q4_K_XL` на decode (**+19–21%**, `62.4–64.8 t/s`), **−2.7 GiB** RSS, полный паритет на `Eval Suite v1` (**15/16** за **`3m 18s`**, быстрее даже `MLX` `3m 36s`). На **5 из 6** агентских задач `pi` быстрее на **−30%** (`62.38s` vs `88.74s`).
- **Риск:** на сложной многофайловой задаче `implement_from_spec` модель зациклилась (`20` ходов, `6` tool errors, `7 974` out tok, `130.88s` vs `35.12s` у baseline), из-за чего суммарный wall-clock в `Agent Suite v1` оказался хуже.
- **Итог:** хороший кандидат на быстрый `Q4_K_M`-тест в реальных задачах `ezh` и для сравнения с `qwen4-low` / `qwen4-nothink`, но пока **не заменяет** базовую `Qwen4-35B-A3B` (`UD-Q4_K_XL` / `Strata`) как дефолт для сложных агентских сессий.
