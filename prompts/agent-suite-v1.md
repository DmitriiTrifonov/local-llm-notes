---
title: "Agent Suite v1 (без Docker, opencode / pi)"
date: 2026-12-21
tags: [prompts, benchmark, agents, opencode, pi, offline]
---

# Agent Suite v1

Лёгкий полностью офлайн-набор из **6 детерминированных агентских задач** без Docker (изолированные рабочие директории в `/tmp`). Предназначен для честного сравнения связок «модель × локальный бекенд × CLI-харнесс» (`opencode` / `pi`) на [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md).

## Почему без Docker на первом этапе

- Нулевой оверхед RAM на виртуальную машину Docker (на 48 GB это критично для 30–35B моделей).
- Чистые замеры `vm.swapusage`, `prefix cache` и реальной скорости `t/s` в многоходовых tool-call сессиях.
- Детерминированная проверка итогового состояния файлов скрытым Python-грейдером (грейдер запускается **после** завершения агента и не попадает в его workspace).

## Состав набора (6 задач)

| ID | Навык | Инструменты | Проверка |
| --- | --- | --- | --- |
| `fix_bug_pytest` | Чтение кода, поиск 2 багов, правка, самопроверка тестами | read / edit / bash | `python3 -m unittest` (скрытые + видимые тесты) |
| `multifile_refactor` | Рефакторинг контракта функции в 3 файлах | read / edit / bash | Импорт + CLI output + unit-тесты |
| `log_analysis_cli` | Анализ 240 строк JSONL-логов с шумом/ошибками, расчёт `p95` | read / bash / write | Точное совпадение `summary.json` со схемой и числами |
| `implement_from_spec` | Реализация модуля по `SPEC.md` (слои конфига, env, типы, dot-path) | read / write / bash | Скрытый набор unittest (10+ проверок) |
| `git_history_fix` | Поиск регрессии в локальном git-репозитории с сохранением новой фичи | bash / read / edit | `python3` тесты на обе функции + чистый рабочий статус |
| `json_schema_migration` | Пакетная миграция 5 JSON-файлов `v1 → v2` (в т.ч. русский UTF-8) | read / bash / write | Точная проверка всех 5 файлов и `migration_report.json` |

## Снимаемые метрики

По каждой паре `(бекенд × харнесс × задача)`:
- `passed` (`pass@1`), `timed_out`, `exit_code`
- `wall_s` — полное wall-clock время задачи
- `turns` — число шагов/ответов модели
- `tool_calls` — всего вызовов инструментов (`read`, `edit`, `write`, `bash` и т.д.)
- `tool_errors` — число ошибок выполнения инструментов
- `tokens_in`, `tokens_out`, `tokens_cached` (если харнесс возвращает их в JSON-потоке)
- `swap_delta_mb` и `lsof` loopback-проверка (только `127.0.0.1`)

## Запуск

Скрипт: [configs/bench-agent-suite.py](../configs/bench-agent-suite.py) (stdlib-only, строгий loopback-guard).

```bash
# Проверка одной задачи
python3 configs/bench-agent-suite.py \
  --harness pi \
  --backend strata \
  --base-url http://127.0.0.1:8080/v1 \
  --task fix_bug_pytest

# Полный прогон 6 задач с сохранением сырых артефактов
python3 configs/bench-agent-suite.py \
  --harness opencode \
  --backend strata \
  --base-url http://127.0.0.1:8080/v1 \
  --timeout 180 \
  --out benchmarks/artifacts/2026-12-21-agent-benchmarks-opencode-pi/strata-opencode
```

## Приватность и изоляция

- `base_url` проверяется на принадлежность к loopback (`127.0.0.1` / `localhost` / `::1`); любые внешние URL отклоняются.
- Для `pi` создаётся изолированный `PI_CODING_AGENT_DIR` во временной папке (`PI_OFFLINE=1`, `PI_TELEMETRY=0`, `--no-extensions --no-mcp --no-skills --no-prompt-templates --no-themes --no-context-files --no-session`).
- Для `opencode` используется `--standalone --format json --auto --archived` и временный `opencode.json` (`OPENCODE_CONFIG`), без изменения пользовательского `~/.config/opencode/`.
