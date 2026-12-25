---
title: "Контрольный прогон MLX + opencode: --prompt-cache-size 1 vs 2 vs 4"
date: 2026-12-25
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
engine: "mlx_lm.server PR #2140"
model: "mlx-community/Qwen4-35B-A3B-4bit-text"
tags: [benchmark, agents, mlx, opencode, prompt-cache, swap, controlled]
---

# Контрольный прогон `MLX + opencode`: `--prompt-cache-size 1` vs `2` vs `4`

Контрольный эксперимент на [Agent Suite v1](../prompts/agent-suite-v1.md) (`opencode v2.6.4`, 6 задач, `timeout=240s`), чтобы отделить эффект переполнения памяти/свопа от поведения модели и харнесса.

- **Baseline (`cache=4`):** [2026-12-21-agent-benchmarks-opencode-pi.md](./2026-12-21-agent-benchmarks-opencode-pi.md)
- **Артефакты и воспроизведение:** [benchmarks/artifacts/2026-12-25-mlx-opencode-prompt-cache/](./artifacts/2026-12-25-mlx-opencode-prompt-cache/) ([reproduce.md](./artifacts/2026-12-25-mlx-opencode-prompt-cache/reproduce.md))
- **Loopback-проверка (`lsof -a`):** на обоих прогонах исключительно `TCP 127.0.0.1:8080 (LISTEN)`.

---

## 1. Сводная таблица (`cache=1` vs `2` vs `4`)

| `--prompt-cache-size` | Pass | Таймауты (`240s`) | Wall-clock | Ходы / Tools / Ошибки | `tokens_in` (uncached) | `tokens_out` | Cache read (`%`) | Макс. `swap_d` | Макс. `swap_after` |
| :---: | :---: | :---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: |
| **`1`** | **`6/6`** | `3` | `875.21s` | `58 / 62 / 0` | `180 332` | `42 236` | `481 398` (`72.7%`) | **`0.0 MB`** | **`1 201.9 MB`** |
| **`2`** | `5/6` | **`2`** | **`821.15s`** | `51 / 58 / 0` | `118 599` | **`27 644`** | `425 632` (`78.2%`) | `+1 777.4 MB` | `3 390.1 MB` |
| **`4`** *(baseline)* | **`6/6`** | `3` | `877.91s` | `45 / 51 / 0` | **`66 102`** | `38 469` | `428 451` (**`86.6%`**) | `+2 235.3 MB` | `4 134.6 MB` |

---

## 2. По задачам

| Задача | `cache=1` (`wall` / `out` / `swap_d`) | `cache=2` (`wall` / `out` / `swap_d`) | `cache=4` (`wall` / `out` / `swap_d`) |
| --- | --- | --- | --- |
| `fix_bug_pytest` | PASS `57.75s` / `2 307` / `0.0 MB` | PASS `29.78s` / `1 006` / `0.0 MB` | PASS `60.97s` / `2 309` / **`+2 235.3 MB`** |
| `multifile_refactor` | **TIMEOUT** `240.01s` / `11 130` / `-7.8 MB` | PASS `219.30s` / `11 562` / `0.0 MB` | **TIMEOUT** `240.01s` / `11 419` / `-107.8 MB` |
| `log_analysis_cli` | **TIMEOUT** `240.01s` / `12 454` / `0.0 MB` | **TIMEOUT** `240.01s` / `2 912` / `0.0 MB` | **TIMEOUT** `240.01s` / `10 174` / `-96.0 MB` |
| `implement_from_spec` | **TIMEOUT** `240.01s` / `12 199` / `0.0 MB` | **TIMEOUT (FAIL)** `240.01s` / `8 556` / `+418.5 MB` | **TIMEOUT** `240.01s` / `10 463` / `+305.3 MB` |
| `git_history_fix` | PASS `57.84s` / `2 552` / `0.0 MB` | PASS `44.98s` / `1 761` / **`+1 777.4 MB`** | PASS `42.66s` / `1 592` / `+131.7 MB` |
| `json_schema_migration` | PASS `39.59s` / `1 594` / `0.0 MB` | PASS `47.07s` / `1 847` / `-136.0 MB` | PASS `54.25s` / `2 512` / `-80.0 MB` |

---

## 3. Выводы

1. **`--prompt-cache-size` напрямую задаёт компромисс «swap vs cache hit» на 48 GB:**
   - При **`cache=1`** рост свопа **полностью исчезает** (`max swap_d = 0.0 MB`, `max swap_after = 1 201.9 MB`), но `cache hit` падает с **`86.6%` до `72.7%`**, а uncached `tokens_in` вырастает в **`2.73×`** (`66.1K → 180.3K`).
   - При **`cache=2`** своп приходит позже (на 4–5-й задачах, `+418.5 MB` и `+1 777.4 MB`), `cache hit` держится на `78.2%`, суммарное время чуть ниже (`821.15s`), но `implement_from_spec` не успел дописать `config_loader` (`5/6`).
2. **Таймауты `240s` НЕ вызваны свопом.** Даже при `cache=1` и `0.0 MB` свопа ровно те же 3 задачи (`multifile_refactor`, `log_analysis_cli`, `implement_from_spec`) упёрлись в `240.01s` с `11–12.5K` output tokens. Значит, раздувание вывода — это свойство связки **`Qwen4-35B-A3B-4bit-text` + жирный промпт `opencode`**, а не нехватки памяти.
3. **Чистота tool-calling идеальна:** **`0/171` ошибок инструментов** суммарно на всех трёх прогонах (`62 + 58 + 51`).
4. **Практическая рекомендация для `MLX + opencode` на 48 GB:** ставить **`--prompt-cache-size 1`** (гарантирует `0 MB` нового свопа при том же `wall_s ≈ 875s`). Для быстрой агентской работы по умолчанию по-прежнему выбирать **`pi` + `Strata` / `llama-server`**.
