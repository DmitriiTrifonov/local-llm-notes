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
