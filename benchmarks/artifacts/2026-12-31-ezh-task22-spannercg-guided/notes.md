# Итог прогона **`ezh` `22-acp-queue-and-steer` — guided `SpannerCG` (`strata-128k` + `opencode acp`)**

- **Дата:** 2026-12-31
- **Base commit (`$HOME/Developer/ezh`):** `38c1fe4`
- **Манифест:** [ezh-matrix-task22-spannercg-guided.json](../../../configs/ezh-matrix-task22-spannercg-guided.json)
- **Статус:** **ABORTED** вручную на **`~14m`** (бюджет `30m`)
- **Swap:** `9 182.44 → 8 760.31 MB` *(фон: Docker `spannercg-omni` + стриминг-сервер)*.

## Что произошло

- В `opencode.log` подтверждено подключение MCP: `mcp connected server=spannercg tools=1`.
- В `opencode v2.6.4` MCP-инструменты вызываются через обёртку **`execute`**: прогон сразу начал с **`3` × `execute`**, но затем всё равно скатился в **`15` × `read`**, **`14` × `grep`**, **`1` × `shell`**.
- **Итог:** **`0` × `edit`, `0` × `write`, нет `.plan.md`** при `~63–76 tok/s` на `Strata`.

## Вывод

Два независимых прогона **`opencode acp` + `Strata`** на `22-acp-queue-and-steer` (`~26m 43s` без подсказки и `~14m` с явным указанием `spannercg_explore`) одинаково увязли в `read`/`grep` и длинном `thinking` без единой правки. Проблема именно в связке **`opencode v2.6.4` (`acp`) + локальный `Qwen4-35B-A3B`**: для реальных задач `ezh` основным харнессом остаётся **`pi` RPC**.
