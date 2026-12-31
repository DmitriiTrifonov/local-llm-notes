# Итог прогона `nemotron-cascade-3-128k-budget-pi-rpc` × `22-acp-queue-and-steer`

- **Дата:** 2026-12-31
- **Base commit (`$HOME/Developer/ezh`):** `37c5690`
- **Статус:** **ABORTED** вручную на `~20m 21s` (бюджет `40m`)
- **Причина остановки:** к `n_tokens = 103 462` (`78.9%` от `128K`) в worktree `0` изменённых файлов, `0` коммитов и отсутствует `.plan.md`.
- **Телеметрия на длинном контексте:** `45.90–48.00 t/s`, `truncated = 0`, `swap = 2721.38 → 2713.38 MB` (`-8.0 MB`, в фоне был запущен Docker).
- **Отчёт:** [2026-12-31-nemotron-cascade-3-eval-and-ezh.md](../../2026-12-31-nemotron-cascade-3-eval-and-ezh.md)
