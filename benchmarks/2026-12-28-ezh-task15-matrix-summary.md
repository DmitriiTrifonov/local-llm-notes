---
title: "Матрица ezh RPC/ACP на задаче 15-tile-shortcuts: сравнение конфигов, .plan.md и диффов"
date: 2026-12-28
tags: [benchmark, ezh, pi-rpc, opencode-acp, qwen4, strata, thinkingless, reasoning, plan-md]
---

# Сводка всех прогонов `ezh` на задаче `15-tile-shortcuts`

Исследование поведения локального стека (`Qwen4-35B-A3B`) на реальной задаче из `$HOME/Developer/ezh/docs/tasks/15-tile-shortcuts.md` через новый автоматизированный пайплайн `ezh start` → `ezh agent rpc|acp --worktree` → `send` / `wait` / `status` / `transcript` → `go test ./...` ([run-ezh-matrix.py](../configs/run-ezh-matrix.py)).

## 1. Сводная таблица всех прогонов

| Серия / Конфиг | Движок | Окно `pi` | `.plan.md` | Таймаут | Wall (s) | Вердикт (`go test ./...`) | Коммит | In / Out / Cached | Swap Δ (MB) |
| --- | --- | :---: | :---: | ---: | ---: | :---: | :---: | ---: | ---: |
| **`muse-q4-low-pi-rpc`** | `llama-server` (dense + DFlash-2, `--thinking low`) | `64K` | **да** | `1800s` | **`680.2`** (`11m 20s`) | **`PASS`** | *коммит есть* (`+186/-33`) | **`73.9K / 8.8K / 1.29M`** | **`-96.1`** |
| **`strata-128k-low-pi-rpc`** | `Strata 128K` (`pi --thinking low`) | **`128K`** | **да** | `1800s` | **`836.5`** (`13m 57s`) | **`PASS`** | *коммит есть* (`+355/-18`) | **`108K / 46.8K / 4.05M`** | **`-360.0`** |
| **`strata-128k-pi-rpc`** | `Strata 128K` | **`128K`** | **да** | `1800s` | **`1002.1`** (`16m 42s`) | **`PASS`** | **`35fb6c1`** | **`128K / 58.4K / 3.41M`** | **`+14.1`** |
| **`qwen4-low-preserve-pi-rpc`** | `llama-server` (`low`, `budget 4096`, preserve) | `64K` | **да** | `1800s` | **`1136.8`** (`18m 57s`) | **`PASS`** | **`0edb0ba`** | **`153K / 40.2K / 2.59M`** | **`+52.7`** |
| **`muse-q4-high-pi-rpc`** | `llama-server` (dense + DFlash-2, `--thinking high`) | `64K` | **да** | `1800s` | **`1493.5`** (`24m 53s`) | **`PASS`** | **`7f43a9b`** (`+251/-32`) | **`122.5K / 13.7K / 1.39M`** | **`-112.1`** |
| `muse-q4-medium-pi-rpc` | `llama-server` (dense + DFlash-2, `--thinking medium`) | `64K` | да | `1800s` | `1805.5` *(timeout)* | `ERROR` *(`internal/core` зелёный, сбой сокета `server`)* | — | `167.5K / 16.1K / 1.81M` | `-128.1` |
| **`qwen4-thinkingless-pi-rpc`** | `llama-server` (`Thinkingless Q4_K_M`, WSP) | `64K` | **да** | `1800s` | `1784.4` (`29m 44s`) | **`PASS`** | **`9f150bb`** | `283K / 60.3K / 4.20M` | `+95.6` |
| `gyro-s-pi-rpc` | `Strata` SSD (`58.5 GB`, `64K`) | `64K` | да | `1800s` | `1812.1` *(timeout)* | `ERROR` *(тесты `RC=0`, `7` файлов, `+197/-9`)* | — | `157K / 34.9K / 2.80M` | **`-1 714.9`** |
| `gemma4-26b-mtp-pi-rpc` | `llama-server` | `64K` | да | `1800s` | `1688.8` | `NO_DIFF` *(текстовая петля `terminal.go`, `8` компактов)* | — | `438K / 36.7K / 1.53M` | `-86.5` |
| `gpt-oss-20b-pi-rpc` | `llama-server` (`MXFP4`) | `64K` | да | `1800s` | `327.7` | `ERROR` *(`peg-native` Harmony parser)* | — | `76K / 12.9K / 1.87M` | `0.0` |
| `gemma4-31b-mtp-pi-rpc` | `llama-server` (dense + MTP) | `64K` | да | `1800s` | `1812.5` *(timeout)* | `ERROR` *(`0` файлов, `6.2K` out)* | — | `190K / 6.2K / 0.79M` | **`+3 445.5`** |
| `muse-q4-pi-rpc` | `llama-server` (dense + DFlash-2) | `64K` | да | `1800s` | `721.0` *(killed)* | `ERROR` *(дефолтный `xhigh` шаблон)* | — | — | `-160.0` |
| `qwen4-pi-rpc` (baseline) | `llama-server` | `64K` | да | `1800s` | `1811.2` *(timeout)* | `ERROR` *(тесты `RC=0`, нет `tile_shortcuts_test.go`)* | — | `207K / 42.7K / 2.63M` | `-72.0` |
| `strata-pi-rpc` | `Strata 128K` | `64K` | да | `1800s` | `1811.1` *(timeout)* | `ERROR` *(тесты `RC=0`, с `toolwindows_test.go`)* | — | `389K / 61.7K / 3.57M` | `+1 027.6` |
| `qwen4-thinkingless-pi-rpc` | `llama-server` | `64K` | нет | `1800s` | `1811.1` *(timeout)* | `ERROR` *(`RC=1`: 2 своих теста)* | — | `286K / 59.0K / 3.55M` | `-160.0` |
| `qwen4-low-pi-rpc` | `llama-server` (`low`, `budget 1024`, `no-preserve`) | `64K` | нет | `1800s` | `1040.0` *(killed)* | `ERROR` *(петля `dbg9..39`)* | — | — | `-886.9` |
| `qwen4-nothink-pi-rpc` | `llama-server` (`--reasoning off`) | `64K` | нет | `1800s` | `889.2` *(killed)* | `ERROR` *(`4` компакта, `59/206` повторов)* | — | — | `-80.0` |
| `qwen4-opencode-acp` | `llama-server` | `64K` | нет | `900s` | `900.9` *(timeout)* | `ERROR` *(недописанный diff)* | — | — | `+768.0` |

### Артефакты прогонов

- [2026-12-27-ezh-task15-shortcuts/](./artifacts/2026-12-27-ezh-task15-shortcuts/summary.md)
- [2026-12-28-ezh-task15-shortcuts-v2/](./artifacts/2026-12-28-ezh-task15-shortcuts-v2/summary.md)
- [2026-12-28-ezh-task15-thinking-compare/](./artifacts/2026-12-28-ezh-task15-thinking-compare/summary.md)
- [2026-12-28-ezh-task15-baseline-strata-30m/](./artifacts/2026-12-28-ezh-task15-baseline-strata-30m/summary.md)
- [2026-12-28-ezh-task15-strata-128k/](./artifacts/2026-12-28-ezh-task15-strata-128k/summary.md)
- [2026-12-28-ezh-task15-thinking-plan/](./artifacts/2026-12-28-ezh-task15-thinking-plan/summary.md)

## 2. Сравнение диффов 3 победителей (`PASS` + коммит)

Базовый коммит в `$HOME/Developer/ezh`: `f7b09f9`.

| Ветка / Коммит | Файлы / Объём | Реализация в `core.go` | Новые файлы | Тесты | Особенности |
| --- | :---: | --- | --- | :---: | --- |
| **`35fb6c1`** (`strata-128k-pi-rpc`) | `10` файлов, `+371 / -19` | `+16 / -1` (явный перехват `Space` + `tileSlotDigit` с проверкой `componentUsesSpace()`) | `tile_slots.go` (`125` строк) | `tile_slots_test.go` (`187` строк) | Самый быстрый (`16m 42s`), минимальный swap (`+14.1 MB`), чистая декомпозиция и подробный commit message |
| **`0edb0ba`** (`qwen4-low-preserve-pi-rpc`) | `10` файлов, `+291 / -19` | `+11 / -1` (`componentLeaderKey` + `componentTileLeader`) | нет (логика добавлена в `terminal.go`, `+128`) | `tile_shortcuts_test.go` (`113` строк) | **Самый экономный по токенам (`40.2K` out / `153K` in)**, всего на `2m` медленнее `Strata 128K` (`18m 57s`), минимальный diff |
| **`9f150bb`** (`qwen4-thinkingless-pi-rpc`) | `11` файлов, `+323 / -19` | **`+4 / -1`** (один вызов `c.componentLeaderKey(k)`) | `tile_slots.go` (`97` строк) | `tile_slots_test.go` (`196` строк) | Самый чистый и короткий патч в `core.go` + обновил `markdown.go`, больше всех тестов (`196` строк), но самый медленный (`29m 44s`) |

Все 3 ветки:
- чисто удалили `.plan.md`,
- обновили `docs/ARCHITECTURE.md`, `docs/ide.md`, `docs/tasks/15-tile-shortcuts.md`, `docs/tasks/README.md`, `internal/core/help.go`, `internal/core/palette.go`, `internal/core/project.go`,
- прошли `go test ./...` (`RC=0`) и не тронули `main`.

## 3. Ключевые выводы

1. **`.plan.md` (короткий чеклист на 5–15 строк) радикально повышает доводимость задач до `PASS`:**
   - `Thinkingless`: `FAIL (2 теста)` → **`PASS` + коммит `9f150bb`**.
   - `qwen4-low-preserve`: петля `dbg9..39` → **`PASS` + коммит `0edb0ba` за `18m 57s`**.
2. **Настоящее окно `128K` в `pi` раскрывает `Strata`:**
   - `in_tok` упал в **3×** (`389K → 128K`),
   - `swap Δ` схлопнулся с **`+1 027.6 MB` до `+14.1 MB`**,
   - **`1002.1s` (`16m 42s`)** — лучший wall-clock из всех 9 прогонов.
3. **Нельзя включать `--no-reasoning-preserve` или `--reasoning off` на многошаговой отладке:** оба варианта (`qwen4-low` и `qwen4-nothink`) теряют нить после компактизации и уходят в петли (`dbg9..39` и `59/206` повторов `chat.go`).
4. **Победитель по балансу для ежедневной работы:**
   - **`strata-128k-pi-rpc`** (`16m 42s`, `+14.1 MB` swap) — лидер по скорости и объёму контекста.
   - **`qwen4-low-preserve-pi-rpc`** (`18m 57s`, `40.2K` out tok, `+52.7 MB` swap) — лучший релизный пресет для `llama.cpp` (на `−31%` меньше генерации, чем `Strata`).
