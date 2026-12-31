# Reproduce: ezh RPC/ACP matrix (`ezh-task20-occ4b`)

- **Дата:** 2026-12-30
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task20-occ4b.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task20-occ4b.json"
```

## Проверка окружения и веток

```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
