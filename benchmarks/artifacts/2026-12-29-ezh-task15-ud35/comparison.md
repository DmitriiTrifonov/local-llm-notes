# A/B сравнение: `qwen4-ud35-low-preserve-pi-rpc` vs старый `qwen4-low-preserve-pi-rpc` (`15-tile-shortcuts`)

- **Дата:** 2026-12-29
- **Базовый коммит (`$HOME/Developer/ezh`):** `f7b09f9` (через временный detached worktree, `main` `88b0e86` не тронут)
- **Ветка / коммит `UD3.5`:** `exp/ezh-task15-ud35/qwen4-ud35-low-preserve-pi-rpc__15-tile-shortcuts` (`016e5b7`)
- **Модель:** `unsloth/Qwen4-35B-A3B-GGUF` `UD-Q4_K_XL` (`UD3.5`, ревизия `b068eeccbecff93347583944ec4d42bca763b8ce`)
- **Пресет:** `qwen4-low-preserve` (`llama-server 1.2.0`, `-c 65536 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --reasoning-effort low --reasoning-budget 4096`)

## 1. Метрики 1-в-1

| Метрика | Старый `qwen4-low-preserve` (`0edb0ba`) | **`UD3.5` `qwen4-low-preserve` (`016e5b7`)** | Дельта | Ориентир: `strata-128k-low` (`285d272`) |
| --- | ---: | ---: | ---: | ---: |
| **Вердикт (`go test ./...`)** | `PASS` | **`PASS`** | = | `PASS` |
| **Wall (s)** | `1 136.8` (`18m 57s`) | **`984.5` (`16m 24s`)** | **`−13.4%` (`−2m 32s`)** | **`836.5` (`13m 57s`)** |
| **Input tokens** | `153.2K` | **`114.4K`** | **`−25.3%`** | `108.1K` |
| **Output tokens** | `40.2K` | **`33.8K`** | **`−16.0%`** | `46.8K` |
| **Cached read (Hit %)** | `2.59M` (`94.4%`) | **`2.72M` (`96.0%`)** | **`+1.6 п.п.`** | `4.05M` (`97.4%`) |
| **Swap Δ (MB)** | `+52.7` | **`−248.1`** | лучше | `−360.0` |
| **Реальные `compactions` (транскрипт)** | `3` | **`2`** | **`−1`** | `1` |
| **`thinking` блоков** | `70` | `75` | `+5` | `53` |
| **`tool calls` (`r/e/w/b`)** | `83` (`15/16/2/50`) | `93` (`22/16/3/52`) | `+10` | `73` (`16/11/3/43`) |
| **Ошибки tool** | `1` (`bash`) | `1` (`edit`) | = | `1` (`bash`) |
| **Diff (`f7b09f9..HEAD`)** | `10` файлов, `+291/-19` | `11` файлов, `+280/-9` | компактнее | `10` файлов, `+355/-18` |
| **`gofmt` / `go vet` / `go test -race`** | PASS | **PASS** (`2.10s`) | = | PASS |

*(Примечание: в `result.json` поле `compactions` всё ещё пишется как `0` из-за бага телеметрии `ezh agent status`; реальные 2 компактизации сняты из `transcript.txt`: `49,277 -> 27,534` и `49,654 -> 27,974`.)*

## 2. Проверка кода и регрессий (`016e5b7`)

- **Плюсы (лучше старого `0edb0ba`):**
  - В `tileSpaceStartsLeader()` корректно исключены `panelChat`, `panelCommit`, **`panelDebug`**, **`panelGit`** (`!c.git.branchForm.active`) и **`panelDB`** (`!c.db.editing`).
  - Нет регрессии `Debug Space` (была у `0edb0ba` и `muse-q4-high` `7f43a9b`) и нет регрессии `Git branchForm Space` (была у `strata-128k` `35fb6c1` и `qwen4-thinkingless` `9f150bb`).
  - Чистая декомпозиция в `internal/core/tile_slots.go` (`86` строк), `136` строк тестов.
- **Найденный дефект:**
  - В `internal/core/core.go` внутри ветки сфокусированного component-тайла вызывается полный `c.leaderKey(k)`, поэтому **`Space a` утекает** (та же регрессия, что у `qwen4-thinkingless` `9f150bb`).
  - `c.leader` не сбрасывается при смене фокуса из тайла (мелочь).

## 3. Вывод

**`UD3.5` уверенно заменяет старый `UD-Q4_K_XL` на реальной агентской задаче:** несмотря на `−8..13% t/s` на коротких HTTP-бенчах, экономия `in_tok` (`−25.3%`), `out_tok` (`−16.0%`), `compactions` (`3 → 2`) и более высокий cache hit (`96.0%`) дали **`−13.4%` wall-clock (`16m 24s` vs `18m 57s`)**, **`−248 MB` swap** и более аккуратную обработку `Debug`/`Git`/`DB` `Space`.

**Чемпионом остаётся `strata-128k-low` (`285d272`):** быстрее на `2m 28s` (`13m 57s`), `1` компакт и `0/7` регрессий.
