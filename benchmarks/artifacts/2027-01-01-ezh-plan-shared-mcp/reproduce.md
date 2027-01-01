# Reproduce: ezh RPC/ACP matrix (`ezh-plan-shared-mcp`)

- **Дата:** 2027-01-01
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-plan-shared-mcp.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-plan-shared-mcp.json"
```

## Примечания к прогону

- **Базовый коммит `ezh`:** `38c1fe4` (`v0.3.13`).
- **Read-only изоляция:** `pi --no-mcp --tools read,grep,find,ls` (все 4 прогона дали `has_diff = false`).
- **Лимит вывода (`maxTokens: 8192`):** в `~/.pi/agent/models.json` для всех 4 моделей стояло `"maxTokens": 8192`. В результате все 3 прогона `Qwen4` оборвались по `length` на финальном ответе, а `muse-q4-high` ушла в таймаут `1800s` (`DFlash-2` просел до `10.1–10.4 t/s`). Для полного плана в Run 2 нужно поднять `maxTokens` до `24576–32768` или разрешить запись плана частями в один файл.
- **Проверка результатов:** `evaluation.md`, `summary.md`, `*/extracted-plan.md`.


```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
