---
title: "Реальная задача в ezh + pi RPC на llama-server (Qwen4-35B-A3B, 64K)"
date: 2026-12-24
hardware: "Apple M5 Pro 48GB"
engine: "llama.cpp 1.2.0 (build 13368, commit 7b923e60a)"
tags: [benchmark, agents, ezh, pi, rpc, llama-cpp, qwen4, real-task]
---

# Замер: реальная задача в `ezh` + `pi --mode rpc` (`Qwen4-35B-A3B`, `-c 65536`)

Первый замер на реальной рабочей задаче через редактор `ezh` и прозрачную обёртку [bench-ezh-pi.py](../configs/bench-ezh-pi.py), перехватывающую `ezh <-> pi --mode rpc`.

## Окружение

- **Железо:** [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md)
- **Движок и версия:** [llama.cpp](../engines/llama-cpp.md) `1.2.0` (build `13368`, commit `7b923e60a`)
- **Модель:** `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL`
- **Флаги / особенности:** `./configs/serve-llama-preset.sh qwen4 8080 65536` (`--offline --host 127.0.0.1 -ngl 99 -c 65536 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj`)
- **Харнесс:** `ezh` → `pi --mode rpc` (`thinkingLevel: "off"` в `pi`, `PI_OFFLINE=1`, `PI_TELEMETRY=0`)
- **Целевой репозиторий:** `$HOME/Developer/ezh` (`main` @ `119b03d`)

## Задача

Два последовательных промпта в одной живой RPC-сессии:
1. **`req-9` (`258.5s`, `21` ход):** «Хочу с помощью мышки закрывать удаленные файлы в редакторе, а не только через `:tabclose`!»
2. **`req-10` (`95.5s`, `9` ходов):** коммит, пуш и новый тег с релизом (без ожидания darwin-раннера).

Между промптами — пауза пользователя `95.4s` (проверка результата и подтверждение релиза).

## Результаты

| Метрика | Значение |
| --- | ---: |
| Общее время `ezh` / активное время `pi` | `515.45s` / `500.28s` (`exit 0`) |
| Работа агента (промпт 1 + промпт 2) | `258.5s` + `95.5s` = **`354.0s`** |
| Время LLM / время инструментов | **`305.22s`** / **`48.78s`** (макс. `bash` = `17.88s`) |
| Ходы / `tool calls` / **`tool errors`** | `30` / `35` (`bash`: `25`, `edit`: `6`, `read`: `4`) / **`0`** |
| `stopReason` | `28 × toolUse`, `2 × stop` (**`0` обрезок**) |
| Токены (`in` / `out` / `cached`) | `29 530` / `12 778` / **`840 164`** |
| **Cache hit rate** | **`96.6%`** |
| **Стартовый контекст (`turn 1`)** | `6 168` токенов |
| **Пик контекста (`in + cache` / `+ out`)** | **`41 315` (`63.0%`)** / **`42 066` (`64.2%` от `65536`)** |
| **Эфф. скорость (`out / turn_dur`)** | **`41.87 t/s`** (пик `46.0–48.2 t/s` на `31–35K`; на `41K` — `40.8 t/s`) |
| Объём `thinking` / `text` | `29 024` / `4 364` символов (`6.7×`) |
| **Swap (`before` → `after` / `delta`)** | `1835.0 MB` → `1835.0 MB` (**`0.0 MB`**) |
| Сеть (`server-lsof.txt`) | Только `127.0.0.1:8080 (LISTEN)` |

*Сырые артефакты:* [artifacts/2026-12-24-ezh-pi-my-real-task/](./artifacts/2026-12-24-ezh-pi-my-real-task/) (`reproduce.md`, `summary.json`, `summary.md`, `rpc-meta.jsonl`, `rpc-in.jsonl`, `rpc-out.jsonl`, `server-lsof.txt`, `git-diff-stat.txt`).

## Команда замера

```bash
# 1. Запустить локальный сервер с -c 65536
./configs/serve-llama-preset.sh qwen4 8080 65536

# 2. Запустить ezh через прозрачный RPC-логгер pi
python3 configs/bench-ezh-pi.py \
  --topic my-real-task \
  --target "$HOME/Developer/ezh" \
  --base-url http://127.0.0.1:8080/v1
```

## Выводы

- **Переход на `-c 65536` полностью оправдан на реальной задаче:** сессия дошла до **`41.3K` промпта (`42.1K` с ответом)**. На прежнем `-c 32768` она гарантированно оборвалась бы ещё на `turn 11–12` (`30.4K–31.2K`) посреди первой задачи.
- **Prefix cache в `ezh` + `pi` + `llama-server` держит `96.6%`:** даже после паузы `95.4s` между промптами кэш слота полностью сохранился (`turn 22`: всего `52` новых токена из `35 698`).
- **Надёжность `Qwen4-35B-A3B` — `0/35` ошибок инструментов:** все `25` `bash`, `6` `edit` и `4` `read` (включая git-релиз и тег) прошли чисто, `0` failed RPC-ответов и `0.0 MB` прироста swap.
- **Важная находка про `thinking`:** даже при `thinkingLevel: "off"` в `pi`, `llama-server` всё равно генерит `thinking` (`29 024` символов vs `4 364` символов `text`). Один `turn 8` (`2 473` tok, `9 245` символов thinking) занял `52.55s` (**17% всего времени LLM**). Это главный резерв ускорения при отключении `enable_thinking` / `--no-reasoning-preserve` на рутинных шагах.
- **Стартовый промпт через `ezh` заметно больше голого `pi`:** `6 168` токенов на `turn 1` против `~1.5K` у голого `pi` в [Agent Suite v1](./2026-12-21-agent-benchmarks-opencode-pi.md) (но всё ещё меньше `~9.3K` у `opencode`).
- **Улучшение инструмента:** `bench-ezh-pi.py` обновлён, чтобы сохранять `git diff --stat <start_commit>..HEAD` (а не только unstaged diff), поскольку агент сам закоммитил изменения во втором промпте.
