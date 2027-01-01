# Reproduce: ezh RPC/ACP matrix (`ezh-task24-s1-1`)

- **Дата:** 2027-01-01
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task24-s1-1.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task24-s1-1.json"
```

## Результат

- **Коммит в worktree:** `6365444` (`exp/ezh-task24-s1-1/strata-128k-pi-rpc__24-shared-mcp-s1-1`, от `38c1fe4`).
- **Файлы:** `internal/config/config.go` (`+8`), `internal/config/mcp.go` (`+409`), `internal/config/mcp_test.go` (`+663`), рабочее дерево чистое.
- **Проверка:** `go test -count=1 -race ./internal/config` (`1.232s`), `CGO_ENABLED=0 go test -tags notreesitter ./internal/config`, `go vet ./internal/config`, `gofmt -l internal/config` — все PASS.


```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
