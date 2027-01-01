# Reproduce: ezh RPC/ACP matrix (`ezh-task24-s1-2`)

- **Дата:** 2027-01-01
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task24-s1-2.json`
- **Репозиторий:** `$HOME/.ezh/state/worktrees/bench-ezh-task24-s1-1/exp-ezh-task24-s1-1-strata-128k-pi-rpc__24-shared-mcp-s1-1`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task24-s1-2.json"
```

## Результат

- **Коммит в worktree:** `6228fef` (`exp/ezh-task24-s1-2/strata-128k-pi-rpc__24-shared-mcp-s1-2`, от `6365444`).
- **Файлы:** `internal/server/mcp.go` (`+67`), `mcp_test.go` (`+619`), `session.go` (`+11`), `acp.go` (`+15`), `cmd/ezh/main.go` (`+27`), `git_test.go` (`+10`), удалены `spannercg.go` и `spannercg_test.go`. Рабочее дерево чистое.
- **Проверка:** `go test -count=1 -race ./internal/server -run 'TestACPAgent.*MCPServers|TestACPClearPromptClearsTranscript'` (`1.696s`), `go test ./internal/server ./cmd/ezh` (`7.057s` / `2.652s`), `go vet ./internal/server ./cmd/ezh`, `gofmt` — все PASS.


```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
