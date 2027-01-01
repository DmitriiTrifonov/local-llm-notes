# Reproduce: ezh RPC/ACP matrix (`ezh-plan-shared-mcp-r2`)

- **Дата:** 2027-01-01
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-plan-shared-mcp-r2.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-plan-shared-mcp-r2.json"
```

## Примечания к прогону

- **Базовый коммит `ezh`:** `38c1fe4` (`v0.3.13`).
- **Изменение относительно Run 1:** в `~/.pi/agent/models.json` для `qwen4-35b-a3b-128k` поднят `"maxTokens": 24576` (вместо `8192`). `muse-q4-high` исключён после таймаута `30m` в Run 1.
- **Read-only изоляция:** `pi --no-mcp --tools read,grep,find,ls` (`has_diff = false` у всех 3 конфигов, все остановились естественно по `stop`).
- **Проверка результатов:** `final-decision.md`, `summary.md`, `judge-pack/plan-{A,B,C}.md`.


```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
