# Reproduce: ezh RPC/ACP matrix (`ezh-task15-ud35`)

- **Дата:** 2026-12-29
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task15-ud35.json`
- **Репозиторий:** `$HOME/Developer/ezh-base-f7b09f9`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task15-ud35.json"
```

## Проверка окружения и веток

```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
