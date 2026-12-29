# Reproduce: ezh RPC/ACP matrix (`ezh-task16-winners`)

- **Дата:** 2026-12-29
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task16-winners.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task16-winners.json"
```

## Проверка окружения и веток

```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
