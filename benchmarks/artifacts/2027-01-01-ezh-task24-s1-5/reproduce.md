# Reproduce: ezh RPC/ACP matrix (`ezh-task24-s1-5`)

- **Дата:** 2027-01-01
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task24-s1-5.json`
- **Репозиторий:** `$HOME/.ezh/state/worktrees/bench-ezh-task24-s1-4/exp-ezh-task24-s1-4-strata-128k-pi-rpc__24-shared-mcp-s1-4`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task24-s1-5.json"
```

## Результат

- **Коммит в worktree:** `7098f3a` (`exp/ezh-task24-s1-5/strata-128k-pi-rpc__24-shared-mcp-s1-5`, от `883dd91`).
- **Файлы:** `AGENTS.md`, `docs/ARCHITECTURE.md`, `docs/agents.md`, `docs/tasks/24-shared-mcp.md`, `docs/tasks/README.md` (`5` файлов, `+314/-6`). Рабочее дерево чистое.
- **Финальный gate:** `make check` (`go vet ./...`, `go test ./...`, `CGO_ENABLED=0 go test -tags notreesitter ./...`), `make size-check` (**`13 835 362` bytes** < `15 728 640`), `gofmt -l .` — все PASS.


```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
