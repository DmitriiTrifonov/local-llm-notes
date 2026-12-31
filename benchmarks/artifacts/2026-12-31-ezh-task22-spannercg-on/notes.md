# Итог прогона **Arm A (`with SpannerCG`)**: `strata-128k-opencode-acp` × `22-acp-queue-and-steer`

- **Дата:** 2026-12-31
- **Base commit (`$HOME/Developer/ezh`):** `38c1fe4` (`feat(mcp): add SpannerCG code-graph support and onboard repo`)
- **Статус:** **ABORTED** вручную на **`~26m 43s`** (бюджет `40m`)
- **Фон на машине:** Docker (`spannercg-omni`, `localhost:15000`) + фоновый стриминг-сервер (swap вырос `2 681 → 9 298 MB`, после остановки `9 273.81 MB`).

## Что реально произошло (по `server-8080.log`)

- **SpannerCG был запущен и подключён** (`mcp connected server=spannercg tools=1` в `opencode.log`, `spannercg serve --mcp --path .../exp-ezh-task22-spannercg-ab-strata-128k-opencode-acp__22-acp-queue-and-steer`).
- **Важная поправка по `execute`:** в `opencode v2.6.4` MCP-тулы проксируются через инструмент **`execute`**, поэтому **`5` × `execute`** могли содержать вызовы `spannercg_explore` (прямое имя `spannercg_explore` в `server-8080.log` не появляется).
- Вызовы инструментов за эту сессию:
  - `45` × `read`
  - `19` × `grep`
  - `5` × `execute`
  - `4` × `shell`
  - **`0` × `edit`, `0` × `write`, `0` × `spannercg*`, нет `.plan.md`.**
- Контекст вырос до **`70 963` tok** (`Strata` держала `63–82 tok/s`).
- `opencode acp` **7 раз** ставил параллельные запросы в очередь однослотовой `Strata` (например, `waited 66 s for the engine`).

## Вывод

**Без явной инструкции в промпте / `AGENTS.md` модель (`Qwen4-35B-A3B`) игнорирует `spannercg_explore` и уходит в `45 read + 19 grep`.** А связка `opencode acp` + однослотовая `Strata` теряет время ещё и на очереди параллельных запросов.

Arm B (`without SpannerCG`) **не запускался**, т.к. сравнивать `0` вызовов SpannerCG с `0` бессмысленно. Следующий шаг: либо явно упомянуть `spannercg_explore` в `AGENTS.md`/промпте (и включить `explore,node,search,callers` в `[spannercg] tools`), либо проверять SpannerCG в одном A/B на более компактном харнессе.
