---
title: "Реальная задача в ezh + pi на llama-server (Muse-Glimmer-1.5-30B UD-Q6_K_XL + DFlash-2, 64K)"
date: 2026-12-25
hardware: "Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory"
engine: "llama.cpp 1.2.0 (build 13368, commit 7b923e60a)"
tags: [benchmark, agents, ezh, pi, llama-cpp, muse-glimmer, dflash2, real-task]
---

# Замер: реальная задача в `ezh` + `pi` (`Muse-Glimmer-1.5-30B UD-Q6_K_XL + DFlash-2`, `-c 65536`)

Попытка выполнить реальную длинную задачу в `$HOME/Developer/ezh` на `muse-q6`. **Задача не была решена**, сессия растянулась на **2ч 35м 50с** и была остановлена.

## Окружение

- **Железо:** [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md)
- **Движок и версия:** [llama.cpp](../engines/llama-cpp.md) `1.2.0` (build `13368`, commit `7b923e60a`)
- **Модель:** `unsloth/Muse-Glimmer-1.5-30B-GGUF:UD-Q6_K_XL` + `dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf`
- **Флаги сервера:** `./configs/serve-llama-preset.sh muse-q6 8080 65536` (`--offline --host 127.0.0.1 -ngl 99 -c 65536 -np 1 -fa on -ctk q8_0 -ctv q8_0 --model-draft ... --spec-type draft-dflash2 --spec-draft-n-max 15 -ngld 999 --metrics`)
- **Целевой репозиторий:** `$HOME/Developer/ezh` (`main`, `7f354cf` → `6ec4c8c`, `15` файлов, `+356/-16`)
- **Обёртка:** `./configs/bench-ezh-pi-muse.sh --target "$HOME/Developer/ezh"`
- **Артефакты:** [artifacts/2026-12-25-ezh-pi-muse-q6/](./artifacts/2026-12-25-ezh-pi-muse-q6/) (`summary.json`, `summary.md`, `reproduce.md`, `server-lsof.txt`, `git-diff-stat.txt`)
- **Источник таймингов LLM:** `$HOME/.local/state/local-llm/server-8080.log` (`2 936` строк; RPC-трассировка `rpc-*.jsonl` не записалась, см. ниже).

## Сводка

| Метрика | Значение |
| --- | ---: |
| Wall-clock (`ezh`) | **`9 349.5s`** (2ч 35м 50с, `exit 0`) |
| Работа `llama-server` | `~147 min` (`n_slots = 1`, `n_ctx_slot = 65536`) |
| Пик контекста | **`50 037` токенов** (`76.4%` от `65536`) |
| **Swap (`before` → `after` / `delta`)** | `2 167.62 MB` → `2 997.06 MB` (**`+829.44 MB`**) |
| Сеть (`server-lsof.txt`) | Только `127.0.0.1:8080 (LISTEN)` |
| Итог задачи | **FAIL** (не решена; 2 отмены `cancel task`) |
| `pi_invocations` / `rpc_*_events` | `0` / `0` (лог `rpc-*.jsonl` не создался) |

## Характерные тайминги из `server-8080.log`

### 1. Деградация DFlash-2 на контексте `30K–50K`

В синтетическом [Agent Suite v1](./2026-12-21-muse-glimmer-1.5-30b-quants-dflash.md) `UD-Q6_K_XL + DFlash-2` держала `draft acceptance = 45.5%` (`23–47 t/s`). На реальном коде/рассуждениях при `30–49K` токенов acceptance проваливался до **`10.1–16%`**, и генерация становилась **медленнее голой модели (`9.9 t/s`)**:

| Task | `n_tokens` | `eval` (tok) | `tg` (t/s) | `draft acc` | `mean len` |
| --- | ---: | ---: | ---: | ---: | ---: |
| `167` | `31 113` | `580` | `9.48` | `14.7%` | `3.20` |
| `1110` | `30 427` | `336` | `8.17` | `11.6%` | `2.75` |
| `387` | `35 747` | `464` | `8.29` | `12.5%` | `2.88` |
| `4514` | `35 158` | `376` | `7.91` | `11.7%` | `2.76` |
| `10503` | `41 640` | `820` | `7.15` | `11.1%` | `2.66` |
| `14125` | `42 547` | `649` | `6.96` | `10.1%` | `2.51` |
| `5131` | `44 937` | `577` | `7.38` | `11.4%` | `2.72` |
| `14746` | `46 380` | `1 121` | `7.14` | `11.1%` | `2.67` |
| `5469` | `~47–48K` | `1 200` | **`6.83`** | — | — |
| `8169` | `48 955` | `489` | **`6.80`** | `10.4%` | `2.55` |

### 2. Тяжёлые паузы на prefill / LRU-вытеснении кэша

- `task 4088`: cold prefill `28 581` tok = **`112.3s`** (`254.5 t/s`).
- `task 8376` (после LRU-evict `1.18 GiB` + `3.02 GiB` на `49 122` tok): `prompt eval = 42.2s` (`11 804` tok @ `279.7 t/s`) + `eval = 379.3s` (`4 930` tok @ `13.0 t/s`) = **`421.5s`** (7 мин на 1 запрос).
- `task 10039`: cold prefill `36 617` tok = **`152.5s`** (`240.1 t/s`) ради ответа в `56` токенов.
- `task 15357` (после LRU-evict `3.02 GiB` на `49 888` tok): `prompt eval = 57.2s` (`15 268` tok @ `266.9 t/s`) + `eval = 691.1s` (`8 192` tok — упёрлась в `maxTokens: 8192`) = **`748.3s`** (**12.5 мин на 1 запрос**).
- Отменены пользователем (`cancel task`): `task 690` (`41 876` tok) и `task 17542` (`15 274` tok).

## Примечание по инструментарию (`rpc-*.jsonl`)

В [bench-ezh-pi.py](../configs/bench-ezh-pi.py) был исправлен баг с перехватом интерактивного `pi` (добавлен `os.execv` при отсутствии `--mode rpc`). В результате этого прогона `pi_invocations` оказался `0` (скорее всего, `pi` внутри `ezh` вызывался без `--mode rpc` или использовалась уже живая сессия), поэтому метрики сессии восстанавливались напрямую из `server-8080.log`.

## Выводы

1. **`Muse-Glimmer-1.5-30B UD-Q6_K_XL + DFlash-2` не годится для длинных реальных сессий (`30K–50K`) на M5 Pro 48 GB:** на живом коде acceptance DFlash-2 падает до `10–16%`, dense-модель замедляется до **`6.8–8.3 t/s`**, prefill держится на **`240–280 t/s`**, а swap вырастает на **`+829 MB`**.
2. **Контраст с `Qwen4-35B-A3B` (MoE):** в [аналогичной сессии](./2026-12-24-ezh-pi-real-task.md) `Qwen4-35B-A3B` на `-c 65536` дошла до `42.1K` при **`41.87 t/s`** (`0/35` ошибок, **`0.0 MB` swap delta**).
3. **Следующий шаг:** проверить 4-битный пресет **`muse-q4`** (`UD-Q4_K_XL + DFlash-2`, `-10 GiB` RSS) — посмотреть, уйдёт ли swap и вытянет ли он задачу быстрее.
