# `ezh` Real-Task Benchmark Ledger

Единый журнал прогонов локальных LLM на **реальных задачах** из репозитория `ezh` (`docs/tasks/01..18`).

- **Шаблон для нового прогона:** [templates/ezh-task-run.md](../templates/ezh-task-run.md)
- **Скрипт-шим для снятия телеметрии:** [configs/bench-ezh-pi.py](../configs/bench-ezh-pi.py)
- **Стендовое правило сравнения:**
  - На *разных* задачах сравниваем стабильность, `pp/tg`, `cache hit %`, `tool errors`, `swap_delta` и примерный масштаб времени.
  - Для *прямого A/B* двух моделей или настроек — запускаем на одном `task_id` и одном `base_commit`.

---

## 1. Завершённые прогоны (`ezh` + `pi`)

| Дата | Задача / коммиты | Модель / квант / drafter | Движок и настройки | Статус | Wall-clock / Active LLM | `pp` / `tg` (t/s) | Пик `ctx` / Cache % | Turns / Tools / Err | `swap_d` | Отчёт |
| --- | --- | --- | --- | :---: | ---: | ---: | ---: | :---: | ---: | --- |
| 2026-12-24 | `my-real-task` (фича + релиз с тегом) | `Qwen4-35B-A3B` (`UD-Q4_K_XL`) | `llama.cpp 1.2.0`, `-c 65536 -ctk q8_0`, `pi v1.5.2` | **PASS** | — *(2 промпта)* | — / **`41.87`** эфф. | `42 066` / **`96.6%`** | `30 / 35 / 0` | **`0.0 MB`** | [отчёт](./2026-12-24-ezh-pi-real-task.md) |
| 2026-12-25 | `6ec4c8c..c1a02de` (dirty tab prompt) | `Muse-Glimmer-1.5-30B` (`UD-Q6_K_XL + DFlash-2`) | `llama.cpp 1.2.0`, `-c 65536 -ctk q8_0`, `pi` | **FAIL** | `2ч 35м 50с` (`9 349.5s`) | `240–280` / `6.8–8.3` @ `30–50K` | `50 037` / *(2× LRU evict)* | — *(макс. запрос `748.3s`)* | `+829.4 MB` | [отчёт](./2026-12-25-ezh-pi-muse-q6.md) |
| 2026-12-25 | `6ec4c8c..c1a02de` (`8` файлов, `+583/-12`) | `Muse-Glimmer-1.5-30B` (`UD-Q4_K_XL + DFlash-2`) | `llama.cpp 1.2.0`, `-c 65536 -ctk q8_0`, `pi` | **PASS** | `64м 37с` / **`50.7 min`** *(ог.: старт DeepSeek ~7м 13с)* | `305.1` / `25.96` med (`19.59` wtd) | `40–50K` / `acc 24.2%` | `79` задач / `0` отмен / `0` trunc | **`-216.0 MB`** | [отчёт](./2026-12-25-ezh-pi-muse-q4.md) |
| 2026-12-28 | `15-tile-shortcuts` (`S`, `f7b09f9`) — 6 `PASS`-веток | `Strata` (`128K` low/default), `UD-Q4_K_XL`, `Thinkingless`, `Muse Q4` (low/high) | `Strata 0.1.85` / `llama.cpp 1.2.0`, `pi 1.11.0` | **6 PASS** | `11м 20с` (`muse-q4-low`) – `29м 44с` (`thinkingless`) | лидер: **`strata-128k-low`** (`13м 57с`, **`9.20/10`**, `0/7` регрессий, `15.81 kJ`) | `91.9–97.4%` cache | `42–133` tools / `0–1` err / `1–6` compact | `-360.0` .. `+95.6 MB` | [сводка](./2026-12-28-ezh-task15-matrix-summary.md), [аудит](./artifacts/2026-12-28-ezh-task15-final-judge/independent-audit.md) |
| 2026-12-29 | `15-tile-shortcuts` (`S`, `f7b09f9`, A/B `UD3.5`) | `Qwen4-35B-A3B UD3.5` (`UD-Q4_K_XL`, `qwen4-low-preserve`) | `llama.cpp 1.2.0`, `-c 65536`, `pi 1.11.0` | **PASS** (`016e5b7`) | **`16м 24с`** (`984.5s`, `−13.4%` vs `0edb0ba`) | — *(in `−25.3%`, out `−16.0%`)* | `114.4K` in / **`96.0%`** cache | `2` compact / `1` err (`edit`) | **`-248.1 MB`** | [сравнение](./artifacts/2026-12-29-ezh-task15-ud35/comparison.md) |
| 2026-12-29 | `16-general-diff-view` (`M`, `88b0e86`) | 3 `PASS`: `strata-128k`, `strata-128k-low`, `qwen4-ud35-128k-low-preserve`; 2 `FAIL`: `muse-q4-high`, `qwen4-ud35-64k` | `Strata` / `llama.cpp 1.2.0` (`128K` / `64K`), `pi 1.11.0` | **3 PASS / 2 FAIL** | `18м 19с` – `30м 12с` (`muse`/`64K`: timeout `~40м`) | лидер PR: **`strata-128k`** (`a5296da`, **`8.17/10`**, `30м 12с`, `34.69 kJ`) | `98.4%` cache (`ud35-128k`) | `1–2` compact / `2–17` err (`qwen4-64k`: `13` compact) | `-104.0` .. `+317.9 MB` | [судейство](./artifacts/2026-12-29-ezh-task16-judges/mapping-and-cost.md) |
| 2026-12-29 | `03-structure-breadcrumbs` (`M`, `6502233`) | 3 `PASS`: `qwen4-ud35-128k-budget`, `strata-128k`, `strata-128k-low`; `FAIL`: `muse-q4-high` (2 попытки) | `Strata` / `llama.cpp 1.2.0` (`--reasoning-budget 6144`), `pi 1.11.0` | **3 PASS / 1 FAIL** | `18м 21с` – `47м 16с`\* | лидер PR: **`qwen4-ud35-128k-budget`** (`15af916`, **`7.80/10`**, `−22.4%` out, `50.17 kJ`†) | `152.4–229.2K` in | `1–2` compact / `141–207` tools (`3–4` err) | `+301.1` .. `+2925.8 MB`\* | [судейство](./artifacts/2026-12-29-ezh-task03-judges/mapping-and-cost.md) |
| 2026-12-30 | `20-toolstrip-hints-and-tooltips` (`S`, `69382aa`) | 4 победителя + `OCC-4B-Q8_0` (`4.6 GB`) | `Strata` / `llama.cpp 1.2.0` (`128K` / `64K`), `pi 1.11.0` | **4 PASS / 1 FAIL(1)** | `9м 43с` (`strata-low`) – `29м 16с` (`muse-high`) | лидер PR: **`strata-128k`** (`733bd14`, **`9.67/10`**, `13м 31s`, `17.59 kJ`); `OCC-4B`: `3.53/10` | `61.9–123.0K` in (`OCC-4B`: `99.1%`) | `0–2` compact / `49–109` tools (`0–11` err) | `-2822` .. `-56 MB` | [судейство](./artifacts/2026-12-30-ezh-task20-judges/mapping-and-cost.md) |
| 2026-12-30 | `21-acp-permission-allow-always` (`S/M`, `35f8c41`) | 4 победителя: `strata-128k`, `strata-128k-low`, `muse-q4-high`, `qwen4-ud35-128k-budget` | `Strata` / `llama.cpp 1.2.0` (`128K` / `64K`), `pi 1.11.0` | **4 PASS** | `9м 15с` (`strata-low`) – `35м 52с` (`muse-high`) | лидер PR: **`strata-128k`** (`5c29e7a`, **`9.23/10`**, `17м 56с`, `23.88 kJ`) | `46.2–121.8K` in | `0–3` compact / `57–81` tools (`0–4` err) | `-32.0` .. `+295.1 MB` | [судейство](./artifacts/2026-12-30-ezh-task21-judges/mapping-and-cost.md) |
| 2026-12-31 | `22-acp-queue-and-steer` (`M`, `37c5690`) | `Nemotron-Labs-Cascade-3-30B-A3B Q5_K_M` | `llama.cpp 1.2.0`, `-c 131072`, `--reasoning-budget 4096`, `pi` *(Docker в фоне)* | **ABORTED** | `~20м 21с` *(остановлен)* | `45.9–48.0 t/s` @ `99.8–103.5K` | `103 462` tok (`78.9%`) | `0` правок / нет `.plan.md` | **`-8.0 MB`** | [отчёт](./2026-12-31-nemotron-cascade-3-eval-and-ezh.md) |
| 2026-12-31 | `22-acp-queue-and-steer` (**`M` (`60м`)**, `38c1fe4`) | **`4/4` победителей:** `strata-128k`, `muse-q4-high`, `qwen4-ud35-128k-budget`, `strata-128k-low` | `Strata 0.1.85` / `llama.cpp 1.2.0`, `pi 1.11.0` | **4 PASS** | **`30м 33с`** (`strata-128k`) – `39м 43с` (`strata-low`) | **лидер PR (3–0):** **`strata-128k`** (`92103e4`, **`8.63/10`**, **`39.14 kJ`**); `muse`: `5.13/10` | `131.0–227.1K` in | `1–3` compact | **`-1116.4`** .. `-8.0 MB` | [судейство](./artifacts/2026-12-31-ezh-task22-judges/mapping-and-cost.md) |

- **Бюджет / таймаут по размеру задачи** (чтобы зависший или деградировавший прогон не уходил в бесконечность):
  - **`S` (малая: фикс / QoL / шорткаты)** — **`35 мин`** (`2100s`: `08`, `15`, `18`)
  - **`M` (средняя: тема, diff view, settings, LSP outline)** — **`60 мин`** (`3600s`: `02`, `03`, `13`, `16`, `17`)
  - **`L` (крупная: search/replace, splits, undo tree, vim, tree-sitter, MCP, git graph, Lua/multi-client)** — **`120 мин`** (`7200s`: `01`, `04`–`07`, `09`–`12`, `14`)
  - По истечении бюджета — фиксируем **`TIMEOUT` / `PARTIAL`** (что успела сделать и проходят ли тесты).

---

## 2. Очередь задач из `ezh/docs/tasks/` (после M12)

Удобный срез для бенчмарка разных архитектур и настроек:

| Приоритет | ID | Задача (`ezh/docs/tasks/`) | Размер / таймаут | Область | Рекомендуемый кандидат / тест |
| :---: | :---: | --- | :---: | --- | --- |
| High | `01` | `01-project-search-replace.md` | `L` (`120м`) | IDE / Search / Core API | `Qwen4-35B-A3B` (`qwen4` vs `qwen4-low` vs `qwen4-nothink`) |
| High | `02` | `02-themes.md` | `M` (`60м`) | UI / Config | `gpt-oss-20b` (`MXFP4`, `temp=0.7–1.0`, `reasoning_effort=high`) |
| High | `03` | `03-structure-breadcrumbs.md` | `M` (`60м`) | IDE / LSP / UI | `Devstral Small 2 24B` (`UD-Q4_K_XL`) |
| High | `09` | `09-mcp-core-api-parity.md` | `L` (`120м`) | Agents / MCP / Core API | `Muse-Glimmer-1.5-30B` (`UD-Q4_K_XL + DFlash-2`) или `Strata` |
| Medium | `04`–`07`, `11`, `12`, `16` | Splits, Undo Tree, Vim, Tree-sitter, Git Graph, Lua API, Diff View | `L` (`120м`) / `16: M` (`60м`) | Разные слои | По мере выполнения |
| Low | `08`, `10`, `13`–`15`, `17`, `18` | QoL, Multi-client, HTTP Client, WASM, Shortcuts, Settings, Recovery | `S` (`35м`) / `M` (`60м`) / `L` (`120м`) | Полировка | Лёгкие задачи для быстрых моделей (`gpt-oss-20b`, `Gemma 4 26B MTP`) |
