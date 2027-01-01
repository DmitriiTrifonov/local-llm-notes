# Reproduce: ezh RPC/ACP matrix (`ezh-task24-s1-3`)

- **Дата:** 2027-01-01
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task24-s1-3.json`
- **Репозиторий:** `$HOME/.ezh/state/worktrees/bench-ezh-task24-s1-2/exp-ezh-task24-s1-2-strata-128k-pi-rpc__24-shared-mcp-s1-2`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task24-s1-3.json"
```

## Результат

- **Коммит в worktree:** `87d342d` (`exp/ezh-task24-s1-3/strata-128k-pi-rpc__24-shared-mcp-s1-3`, от `6228fef`).
- **Файлы:** `11` файлов (`+201/-57`: `internal/proto/proto.go`, `internal/core/agent{,_test}.go`, `internal/server/{acp,agents,acp_config_test,acp_quota_test,acp_test,mcp_test}.go`, `cmd/ezh/{agent,main_test}.go`). Рабочее дерево чистое.
- **Проверка:** `go test -count=1 -race ./internal/server -run 'TestACPAgent.*MCPServers|TestACPClearPromptClearsTranscript'` (`1.737s`), `go test ./internal/core ./internal/proto ./cmd/ezh`, `go vet`, `gofmt` — все PASS.


```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
