# Reproduce: ezh RPC/ACP matrix (`ezh-task15-baseline-strata-30m`)

- **Дата:** 2026-12-28
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix-task15-baseline-30m.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix-task15-baseline-30m.json"
```

## Проверка окружения и веток

```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
