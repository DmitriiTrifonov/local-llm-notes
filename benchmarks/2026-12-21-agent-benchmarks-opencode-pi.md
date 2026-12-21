---
title: "Агентские бенчмарки: opencode v2.6.4 vs pi v1.5.2 (Strata vs MLX vs llama-server)"
date: 2026-12-21
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
model: "Qwen4-35B-A3B (UD-Q4_K_XL / MLX 4bit-text)"
tags: [benchmark, agents, opencode, pi, strata, mlx, llama-cpp, offline]
---

# Агентские бенчмарки: `opencode v2.6.4` vs `pi v1.5.2`

Первое сквозное сравнение всех трёх локальных бекендов Цикла 1 (`Strata`, `llama-server`, `mlx_lm.server`) в реальном многоходовом агентском цикле с tool-calling на двух CLI-харнессах: **`pi v1.5.2`** и **`opencode v2.6.4`**.

- **Набор задач:** [Agent Suite v1](../prompts/agent-suite-v1.md) — 6 детерминированных задач без Docker в изолированных `/tmp` директориях, скрытый Python-грейдер, таймаут `240s` на задачу.
- **Раннер:** [configs/bench-agent-suite.py](../configs/bench-agent-suite.py) (stdlib-only, строгий loopback-guard, изолированные конфиги `pi`/`opencode`).
- **Сырые артефакты и воспроизведение:** [artifacts/2026-12-21-agent-benchmarks-opencode-pi/](./artifacts/2026-12-21-agent-benchmarks-opencode-pi/) ([reproduce.md](./artifacts/2026-12-21-agent-benchmarks-opencode-pi/reproduce.md)).
- **Проверка сети (`lsof -a`):** на всех трёх бекендах открыт исключительно `TCP 127.0.0.1:8080 (LISTEN)` ([strata-lsof.txt](./artifacts/2026-12-21-agent-benchmarks-opencode-pi/strata-lsof.txt), [mlx-lsof.txt](./artifacts/2026-12-21-agent-benchmarks-opencode-pi/mlx-lsof.txt), [llama-lsof.txt](./artifacts/2026-12-21-agent-benchmarks-opencode-pi/llama-lsof.txt)).

---

## 1. Сводная таблица (все 6 связок)

| Связка (бекенд × харнесс) | Pass | Таймауты (`240s`) | Wall-clock | Ходы / Tools / Ошибки | Токены `in / out` | Cache read (`%`) | Макс. `swap_d` |
| --- | :---: | :---: | ---: | :---: | ---: | ---: | ---: |
| **`llama-server + pi`** | **6 / 6 (100%)** | `0` | **`123.86s`** | `32 / 33 / 3` | `9 671 / 5 564` | `67 153` (**`87.4%`**) | `0.0 MB` |
| **`Strata + pi`** | **6 / 6 (100%)** | `0` | `137.24s` | `36 / 36 / 2` | `23 060 / 7 706` | `94 262` (`80.3%`) | `0.0 MB` |
| `MLX + pi` | `5 / 6 (83.3%)` | `0` | `262.04s` | `33 / 32 / 3` | `14 768 / 13 750` | `68 949` (`82.4%`) | `0.0 MB` |
| **`Strata + opencode`** | **6 / 6 (100%)** | `0` | **`409.40s`** | `47 / 49 / 0` | `92 789 / 8 780` | `458 592` (`83.2%`) | `0.0 MB` |
| `llama-server + opencode` | `5 / 6 (83.3%)` | `1` | `632.67s` | `52 / 55 / 0` | `40 314 / 24 253` | `561 588` (**`93.3%`**) | `0.0 MB` |
| `MLX + opencode` | **6 / 6 (100%)** | **`3`** | `877.91s` | `45 / 51 / 0` | `66 102 / 38 469` | `428 451` (`86.6%`) | **`+2 235.3 MB`** |

---

## 2. По задачам (`wall_s`, `turns`, `tools`, `tok_out`, статус)

### A. Харнесс `pi v1.5.2`

| Задача | `Strata + pi` | `llama-server + pi` | `MLX + pi` |
| --- | --- | --- | --- |
| `fix_bug_pytest` | PASS `13.28s` (`8t/8`, `674 out`) | PASS `15.60s` (`7t/7`, `597 out`) | PASS `12.25s` (`5t/5`, `398 out`) |
| `multifile_refactor` | PASS `12.43s` (`7t/10`, `724 out`) | PASS `30.22s` (`8t/12`, `1411 out`) | PASS `19.23s` (`8t/11`, `935 out`) |
| `log_analysis_cli` | PASS `18.06s` (`3t/2`, `587 out`) | PASS `12.20s` (`3t/2`, `511 out`) | PASS `43.96s` (`8t/7`, `2420 out`) |
| `implement_from_spec` | PASS `63.70s` (`8t/8`, `3997 out`) | PASS `35.12s` (`5t/5`, `1661 out`) | **FAIL** `152.12s` (`3t/2`, `8292 out`) |
| `git_history_fix` | PASS `18.49s` (`6t/5`, `1144 out`) | PASS `19.89s` (`6t/5`, `906 out`) | PASS `19.75s` (`5t/4`, `988 out`) |
| `json_schema_migration` | PASS `11.28s` (`4t/3`, `580 out`) | PASS `10.83s` (`3t/2`, `478 out`) | PASS `14.73s` (`4t/3`, `717 out`) |

### B. Харнесс `opencode v2.6.4`

| Задача | `Strata + opencode` | `llama-server + opencode` | `MLX + opencode` |
| --- | --- | --- | --- |
| `fix_bug_pytest` | PASS `30.23s` (`7t/8`, `513 out`) | PASS `31.00s` (`10t/10`, `877 out`) | PASS `60.97s` (`9t/11`, `2309 out`, **`+2.2 GB swap`**) |
| `multifile_refactor` | PASS `27.28s` (`9t/13`, `1529 out`) | **TIMEOUT** `240.01s` (`15t/19`, `9249 out`) | PASS (timeout) `240.01s` (`10t/18`, `11419 out`) |
| `log_analysis_cli` | PASS `175.81s` (`9t/8`, `1762 out`) | PASS `146.49s` (`9t/10`, `4336 out`) | PASS (timeout) `240.01s` (`6t/5`, `10174 out`) |
| `implement_from_spec` | PASS `98.73s` (`9t/8`, `2491 out`) | PASS `121.16s` (`5t/4`, `5347 out`) | PASS (timeout) `240.01s` (`5t/4`, `10463 out`) |
| `git_history_fix` | PASS `32.26s` (`6t/6`, `1286 out`) | PASS `42.44s` (`6t/6`, `2013 out`) | PASS `42.66s` (`7t/6`, `1592 out`) |
| `json_schema_migration` | PASS `45.09s` (`7t/6`, `1199 out`) | PASS `51.57s` (`7t/6`, `2431 out`) | PASS `54.25s` (`8t/7`, `2512 out`) |

---

## 3. Ключевые выводы

### 1. Почему `opencode` в **3.0–5.1x медленнее** `pi` на тех же моделях
Анализ сырых JSONL-потоков (`events/*.stdout.jsonl`) показал 4 конкретные причины:
1. **Стартовый промпт и схемы инструментов в 6.1x тяжелее:** на самом первом ходе (до чтения файлов) у `pi` **`1 479–1 595` токенов**, а у `opencode` — **`9 298–9 378` токенов**.
2. **Раздутый пиковый контекст:** у `pi` задачи обычно укладываются в `2.4–6.0K` (`11.8K` на `log_analysis_cli`), у `opencode` — **`11.5–21.8K`**.
3. **Больше ходов и повторных чтений:** в среднем `45–52` хода против `32–36` у `pi`. Например, на `log_analysis_cli` (`Strata`) `pi` выполнил `['read', 'bash']` за `18.06s`, а `opencode` — `['read', 'shell', 'shell', 'read', 'shell', 'read', 'shell', 'read']` за `175.81s` (`21 849` tok).
4. **Оверхед `--standalone`:** на каждую задачу `opencode` поднимает отдельный локальный сервис-инстанс.

Плюс `opencode`: **`0` ошибок инструментов** на всех трёх бекендах (`0/155` вызовов), тогда как у `pi` было `2–3` ошибки (модель сама исправляла их в следующем ходе).

### 2. Сравнение бекендов в агентском режиме (`Qwen4-35B-A3B`)
- **`Strata` (`0.1.85-metal`):** единственный бекенд с **`12 / 12 (100%)` и `0` таймаутов** на обоих харнессах, **`0.0 MB` нового swap**. Самый предсказуемый выбор для локальных агентов.
- **`llama-server` (`1.2.0`):** на **`pi`** показал **лучшее время `123.86s` (`6/6`)** и лучший **prefix cache hit rate** среди всех движков (**`87.4%`** на `pi` и **`93.3%`** на `opencode`), `0.0 MB` нового swap.
- **`MLX` (`mlx_lm.server`, PR `#2140`):** в сочетании с тяжёлым `opencode` (`--prompt-cache-size 4`) **вывалился в `+2 235 MB` swap** уже на первой задаче и поймал `3` таймаута из `6` (по `10–11K` output tokens); на `pi` не уложился в `maxTokens=8192` на `implement_from_spec` (`ModuleNotFoundError`).

### 3. Практическая рекомендация для M5 Pro 48 GB
- Для **быстрой локальной агентской работы** по умолчанию — **`pi` + `Strata` (или `llama-server`)**.
- Если нужен **`opencode`**, лучше всего работает **`Strata`** (из-за свободных `9–11 GiB` Metal VRAM и отсутствия swap); для **`MLX` + `opencode`** обязательно снижать `--prompt-cache-size 1` или `2` (либо `--prompt-cache-bytes`).
- В обоих харнессах **`cache_read` составляет `80–93%`** входных токенов — настройка prefix cache критически важна.
