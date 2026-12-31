---
date: 2026-12-31
engine: llama.cpp 1.2.0
model: Nemotron-Labs-Cascade-3-30B-A3B Q5_K_M (bartowski)
preset: nemotron-cascade-3-budget (-c 131072, -ctk/-ctv q8_0, --reasoning-budget 4096)
hardware: Apple M5 Pro (18 CPU / 20 GPU, 48 GB Unified Memory)
---

# `Nemotron-Labs-Cascade-3-30B-A3B Q5_K_M`: `Eval Suite v1` + `ezh` `22-acp-queue-and-steer`

## Краткий вывод

**По скорости и памяти на длинном контексте — отлично, как автономный кодинг-агент в `pi` — не дотягивает до `Qwen4-35B-A3B` (`Strata` / `UD3.5`).**

- **`Eval Suite v1`:** **`13 / 16 (81.2%)`** за **`6m 0s`** (`~67–68 t/s`, swap `-8.0 MB`, `0` внешних сокетов). Все 3 провала — `finish=length` на `3072` токенах (в `eval-quality-suite.py` дефолт `max_tokens=3072` < `--reasoning-budget 4096`, бюджет не успел сработать).
- **`ezh` `22-acp-queue-and-steer` (`base=37c5690`):** остановлен вручную на **`~20m 21s`** — к **`103 462` токенам** (`78.9%` от `128K`) в worktree **0 изменённых файлов, 0 коммитов и нет `.plan.md`**.
- **Сильная сторона:** даже на `103.5K` контексте с запущенным в фоне Docker модель держала **`45.9–48.0 t/s`**, `truncated = 0`, и swap не вырос (**`2721.38 → 2713.38 MB`**).

## 1. `Eval Suite v1` (`nemotron-cascade-3-q5-budget`)

Артефакты: [eval-summary.md](./artifacts/2026-12-31-eval-nemotron-cascade-3-q5-budget/eval-summary.md), [eval-results.json](./artifacts/2026-12-31-eval-nemotron-cascade-3-q5-budget/eval-results.json), [reproduce.md](./artifacts/2026-12-31-eval-nemotron-cascade-3-q5-budget/reproduce.md).

| Категория | Результат | Примечание |
| --- | :---: | --- |
| `coding` | **5 / 6** (`83.3%`) | `code_expr_eval`: `length` (`3072` tok, `45.16s`); `code_topo_sort` едва успела (`3068` tok) |
| `ifeval` | **3 / 4** (`75.0%`) | `ifeval_russian_constraints`: `length` (`3072` tok, `got 0` — осталась в thinking) |
| `math_logic` | **3 / 4** (`75.0%`) | `math_combinatorics`: `length` (`3072` tok) |
| `extraction` | **2 / 2** (`100.0%`) | обе чистые |
| **Итого** | **13 / 16 (`81.2%`)** | **`6m 0s`**, swap `2729.38 → 2721.38 MB` |

*(Для сравнения: `Qwen4-35B-A3B` `UD-Q4_K_XL` / `UD3.5` / `MLX` / `Thinkingless` стабильно дают **`15 / 16 (93.8%)`**.)*

## 2. `ezh` `22-acp-queue-and-steer` (`nemotron-cascade-3-128k-budget-pi-rpc`)

Артефакты: [2026-12-31-ezh-task22-nemotron/](./artifacts/2026-12-31-ezh-task22-nemotron/).

- **Условия:** `llama-server 1.2.0`, `nemotron-cascade-3-budget` (`-c 131072`, `--reasoning-budget 4096`), `pi --model nemotron-cascade-3-128k`, `base=37c5690`. Во время прогона в фоне был запущен Docker.
- **Статус:** **ABORTED (`~20m 21s`)** — после `103 462` токенов (`78.9%` от `128K`) агент так и не написал `.plan.md` и не сделал ни одной правки (`git status --short` пуст).
- **Поведение на длинном контексте:**
  - `99 810` tok: `eval = 4 211 tok`, **`48.00 t/s`**, `truncated = 0`
  - `101 010` tok: `eval = 777 tok`, **`47.77 t/s`**, `truncated = 0`
  - `101 623` tok: `eval = 164 tok`, **`47.59 t/s`**, `truncated = 0`
  - `101 832` tok: `eval = 147 tok`, **`47.12 t/s`**, `truncated = 0`
  - `103 462` tok: `eval = 835 tok`, **`45.90 t/s`**, `truncated = 0`
- **Память:** swap **`2721.38 → 2713.38 MB`** (`-8.0 MB`) даже при запущенном Docker; `0` внешних сокетов.

## Решение

Не добавлять `Nemotron-Labs-Cascade-3-30B-A3B Q5_K_M` в основной пул победителей `ezh`: архитектура (`Mamba-2 + MoE + Attn`) отлично держит **`46–48 t/s` на `103K`** без swap, но сама модель склонна к сильному overthinking/перечтению без перехода к действию (`RE Suite v1`: `1/6`, `Eval Suite v1`: `13/16` с `3× length`, `ezh` `22`: `0` правок за `20m`). Если возвращаться к ней позже — только с более жёстким `--reasoning-budget 1536–2048` или отдельным режимом `low` / `no-thinking`.
