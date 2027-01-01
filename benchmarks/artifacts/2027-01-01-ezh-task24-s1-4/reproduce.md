# Reproduce: ezh RPC/ACP matrix (`ezh-task24-s1-4`)

- **Дата:** 2027-01-01
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task24-s1-4.json`
- **Репозиторий:** `$HOME/.ezh/state/worktrees/bench-ezh-task24-s1-3/exp-ezh-task24-s1-3-strata-128k-pi-rpc__24-shared-mcp-s1-3`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task24-s1-4.json"
```

## Результат

- **Коммит в worktree:** `883dd91` (`exp/ezh-task24-s1-4/strata-128k-pi-rpc__24-shared-mcp-s1-4`, от `87d342d`).
- **Файлы:** `cmd/ezh/main.go` (`+133/-20` / `153` lines changed), `cmd/ezh/main_test.go` (`+295`). Рабочее дерево чистое.
- **Проверка:** `go test -count=1 ./cmd/ezh` (`2.811s`), `go vet ./cmd/ezh`, `gofmt -l cmd/ezh` — все PASS.


```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
