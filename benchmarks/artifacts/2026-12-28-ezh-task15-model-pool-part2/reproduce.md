# Reproduce: ezh RPC/ACP matrix (`ezh-task15-model-pool-part2`)

- **Дата:** 2026-12-28
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task15-pool-part2.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task15-pool-part2.json"
```

## Проверка окружения и веток

```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
