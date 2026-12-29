# Судейский разбор всех прогонов задачи `15-tile-shortcuts`

> [!IMPORTANT]
> **Обновление от 2026-12-28 (независимый аудит):** слепой судья, оценка стоимости/GPU-энергии и единый регрессионный тест-набор **изменили лидера** с `muse-q4-high` (`7f43a9b`) на **`strata-128k-low` (`285d272`, `9.20/10`, `0/7` регрессий, `15.81 kJ`)**. Подробности — в [independent-audit.md](./independent-audit.md).

- **Дата:** 2026-12-28
- **Базовый коммит (`$HOME/Developer/ezh`):** `f7b09f9` (и ранние smoke-прогоны на `b457c05` / `84841b4`)
- **Спецификация:** `docs/tasks/15-tile-shortcuts.md`
- **Критерии оценки:**
  1. Соответствие ТЗ (`Scope` + `Acceptance Criteria`, включая `hidden → focused → hidden` из сфокусированного тайла).
  2. Минимальность и чистота кода (меньше строк при полном покрытии требований — лучше).
  3. Тесты и проверки (`make check`, `go test ./...`, `gofmt`, `0` alloc в render path).
  4. Архитектурная чистота (переиспользование хелперов, без магических индексов, обновление доков).

## 1. Все 6 `PASS`-веток (с коммитом и `go test ./...` `RC=0`)

| Место | Кандидат | Коммит | Ветка | `.plan.md` | Diff (`+/-`) | Файл / размер | `core.go` | Тесты | Toolstrip цифры | `Space <n>` из focused тайла | Время | Swap Δ | Оценка |
| :---: | --- | :---: | --- | :---: | :---: | --- | :---: | :---: | :---: | :---: | ---: | ---: | :---: |
| **🥇 1** | **`muse-q4-high`** | **`7f43a9b`** | `exp/ezh-task15-muse-effort/muse-q4-high-pi-rpc__15-tile-shortcuts` | да | **`+251/-32`** | `tile_shortcuts.go` (`64`) | `+20/-1` (`tileLeader`) | `117` | **да** (`+3`, `0` alloc) | да (`project`/`problems`/`debug`/`test`) | `24m 53s` | `-112.1 MB` | **9.5/10** |
| **🥈 2** | `strata-128k` | `35fb6c1` | `exp/ezh-task15-strata-128k/strata-128k-pi-rpc__15-tile-shortcuts` | да | `+371/-19` | `tile_slots.go` (`125`) | `+16/-1` (`c.leader`) | `187` | нет | да (вкл. `git`/`db` вне ввода) | `16m 42s` | `+14.1 MB` | **8.8/10** |
| **🥉 3** | `qwen4-thinkingless` | `9f150bb` | `exp/ezh-task15-thinking-plan/qwen4-thinkingless-pi-rpc__15-tile-shortcuts` | да | `+323/-19` | `tile_slots.go` (`97`) | **`+4/-1`** | **`196`** | нет | да (+`markdown.go`) | `29m 44s` | `+95.6 MB` | **8.5/10** |
| **4** | `strata-128k-low` | `285d272` | `exp/ezh-task15-model-pool/strata-128k-low-pi-rpc__15-tile-shortcuts` | да | `+355/-18` | `tile_shortcuts.go` (`122`) | `+3/-1` (`toolPrefix`) | `156` | нет | да (`Space o` на слоте `2`) | **`13m 57s`** | **`-360.0 MB`** | **8.2/10** |
| **5** | `qwen4-low-preserve` | `0edb0ba` | `exp/ezh-task15-thinking-plan/qwen4-low-preserve-pi-rpc__15-tile-shortcuts` | да | `+291/-19` | `terminal.go` (`+128`) | `+11/-1` | `113` | нет | да | `18m 57s` | `+52.7 MB` | **7.8/10** |
| **6** | `muse-q4-low` | `c972080` | `exp/ezh-task15-muse-effort/muse-q4-low-pi-rpc__15-tile-shortcuts` | да | `+186/-33` | `tile_shortcuts.go` (`83`) | `+1/-1` | `57` | да | **НЕТ** (`focused → hide` сломан) | **`11m 20s`** | `-96.1 MB` | **5.5/10** |

## 2. Все остальные прогоны (не вошедшие в `PASS`-финал)

| Кандидат | Серия | `.plan.md` | Время | Итог | Swap Δ | Причина / прогресс |
| --- | --- | :---: | ---: | :---: | ---: | --- |
| `gyro-s` (`58.5 GB` SSD, `64K`) | `model-pool-part2` | да | `30m 12s` | `timeout` | **`-1 714.9 MB`** | `7` файлов (`+197/-9`), `go test RC=0`, не успела тесты/коммит |
| `strata-pi-rpc` (`64K`) | `baseline-strata-30m` | да | `30m 11s` | `timeout` | `+1 027.6 MB` | `toolwindows.go` (`85`) + тесты (`158`), `go test RC=0`, нет коммита |
| `qwen4-pi-rpc` (baseline) | `baseline-strata-30m` | да | `30m 11s` | `timeout` | `-72.0 MB` | `tile_shortcuts.go` (`123`), `go test RC=0`, нет тестов и коммита |
| `muse-q4-medium` (`medium=32`) | `muse-effort` | да | `30m 05s` | `timeout` | `-128.1 MB` | `internal/core` зелёный, flaky сокет `internal/server`, нет коммита |
| `qwen4-thinkingless` | `thinking-compare` | нет | `30m 11s` | `timeout` | `-160.0 MB` | `go test RC=1` (2 своих теста `Space 4`/`Space 9`) |
| `gemma4-26b-mtp` (`64K`) | `model-pool` | да | `28m 09s` | `NO_DIFF` | `-86.5 MB` | `8` компактов → текстовая петля `terminal.go` (в worktree только `.plan.md`) |
| `gpt-oss-20b` (`MXFP4`, `64K`) | `model-pool-part2` | да | `5m 28s` | `ERROR` | `0.0 MB` | Сбой парсера `peg-native` Harmony |
| `gemma4-31b-mtp` (dense + MTP) | `model-pool-part2` | да | `30m 13s` | `timeout` | `+3 445.5 MB` | `0` файлов (`6.2K` out tok) |
| `qwen4-low` (`no-preserve`, `1024`) | `thinking-compare` | нет | `17m 20s` | `killed` | `-886.9 MB` | Петля отладки `dbg9_test.go..dbg39_test.go` |
| `qwen4-nothink` (`--reasoning off`) | `thinking-compare` | нет | `14m 49s` | `killed` | `-80.0 MB` | `4` компакта, `59/206` повторов (`30×` `chat.go`) |
| `qwen4-opencode-acp` (`900s`) | `shortcuts-v2` | нет | `15m 01s` | `timeout` | `+768.0 MB` | Недописанный diff (`tile_toggles.go`, без тестов) |
| `qwen4-pi-rpc` (`900s`) | `shortcuts-v2` | нет | `15m 00s` | `timeout` | `-16.0 MB` | Не успел до коммита (`tile_slots.go` + `tile_slots_test.go`) |
| `strata-pi-rpc` (`128K`, `900s`) | `shortcuts-v2` | нет | `15m 00s` | `timeout` | `+1 390.4 MB` | `0` файлов (`84%` out tok в `thinking`) |
| `qwen4-pi-rpc` (первый запуск) | `shortcuts` | нет | `6m 42s` | **ложный `PASS`** | `0.0 MB` | Пустая ветка (`b457c05`), `go test ./...` прошёл на нетронутом коде |
| `strata-pi-rpc` (`32K`) | `shortcuts` | нет | `57.5s` | **ложный `PASS`** | `-8.0 MB` | `400: 32 766 / 32 768` tok, пустая ветка |
| `qwen4-opencode-acp` | `shortcuts` | нет | `15m 01s` | `timeout` | `+1 589.2 MB` | `turns=0` |

## 3. Про прогоны без `.plan.md`

**Ни один реальный `PASS` + коммит не был получен без `.plan.md`:**
- Все **6** реальных победителей (`7f43a9b`, `35fb6c1`, `9f150bb`, `285d272`, `0edb0ba`, `c972080`) шли **с `.plan.md`**.
- Единственные два «`PASS`» без `.plan.md` в самой первой серии `2026-12-27-ezh-task15-shortcuts` (`qwen4-pi-rpc` `401.9s` и `strata-pi-rpc` `57.5s`) были **ложноположительными** — `go test ./...` просто прошёл на пустой нетронутой ветке (`b457c05`). После этого в `run-ezh-matrix.py` добавили проверку `has_diff` / `NO_DIFF`.
- Ближе всех без `.plan.md` подошла `qwen4-thinkingless` (`thinking-compare`): написала рабочий код и тесты, но упали 2 собственных теста (`Space 4` / `Space 9`, `RC=1`).

## 4. Детальное сравнение кода всех 6 `PASS`-веток

| Ветка (`commit`) | Новые функции (проверено по `git show`) | Сильные стороны | Слабые стороны |
| --- | --- | --- | --- |
| **`7f43a9b`** (`muse-q4-high`) | `toggleTileShortcut`, `toggleTileByID`, `toggleAgentTile` (`64` строки) | Единственная с `0`-alloc цифрами на `toolstrip.go` (`+3` строки); отдельный `tileLeader`; чистый `core.go`; точный `2=Structure`; `117` строк тестов | Не перехватывает `Space <n>` в `git`/`db` (безопасно оставляет им ввод) |
| **`35fb6c1`** (`strata-128k`) | `toggleTileSlot`, `toggleTilePanel`, `toggleAgentTile`, `collapsedIndex`, `componentUsesSpace` (`125` строк) | Самый широкий охват `Space <n>` (вкл. `git`/`db` вне режима ввода); `collapsedIndex` переоткрывает свёрнутые; `187` строк тестов | Вдвое больше кода (`+371/-19`), нет цифр на `toolstrip` |
| **`9f150bb`** (`qwen4-thinkingless`) | `tileSlotKey`, `toggleChatDock`, `toggleDock`, `componentLeaderKey` (`97` строк) | Самый тонкий хук в `core.go` (`+4/-1`); больше всех тестов (`196`); обновил `markdown.go` | Нет цифр на `toolstrip`; дольше всех (`29m 44s`) |
| **`285d272`** (`strata-128k-low`) | `toolSlot`, `toggleToolTile`, `toolSlotChat`, `panelCollapsed`, `toolPrefixKey`, `toolSpaceAllowed` (`122` строки) | Самый быстрый из полных (`13m 57s`, `-360 MB` swap); полезная подсказка `Space o` на слоте `2` | Крупный diff (`+355/-18`), правка `terminal.go` (`+11`), нет цифр на `toolstrip` |
| **`0edb0ba`** (`qwen4-low-preserve`) | `toggleComponentTile`, `toggleTileSlot`, `toggleAgentTile`, `componentTileLeader`, `componentLeaderKey` (в `terminal.go`, `+128`) | Компактный (`+291/-19`), быстрый (`18m 57s`) | Вся логика свалена в `terminal.go` вместо отдельного файла; нет цифр на `toolstrip` |
| **`c972080`** (`muse-q4-low`) | `toggleTileSlot` (`83` строки) | Самый быстрый (`11m 20s`) и короткий (`+186/-33`), есть цифры на `toolstrip` | **Не проходит ТЗ:** нет перехвата `Space <n>` в focused тайле (`core.go` не изменён), сдвинут слот `2=Problems`, магический индекс `toolStripItems[5]` |

## 5. Финальный вердикт судьи

**Для PR в `ezh` выбирать ветку `exp/ezh-task15-muse-effort/muse-q4-high-pi-rpc__15-tile-shortcuts` (коммит `7f43a9b`, оценка `9.5/10`).**

- Единственная из всех 6 `PASS`-веток, которая **целиком выполняет все пункты ТЗ**, включая `0`-alloc цифры хоткеев на `toolstrip.go` (`+3` строки).
- Самый минимальный корректный diff (`+251/-32`, `tile_shortcuts.go` — `64` строки vs `97–125` у остальных).
- Отдельный `tileLeader` в `core.go` не конфликтует с `c.leader` и не ломает ввод в `git`/`chat`/`commit`/`db`.
- Урок для исследования: **скорость ≠ качество PR** — `muse-q4-low` (`11m 20s`) срезала углы, а **`muse-q4-high`** за всего `+5K` out-токенов дала идеальный PR-ready коммит.
