# Reproduce: ezh RPC/ACP matrix (`ezh-rpc-acp-grid`)

- **Дата:** 2026-12-27
- **Манифест:** `$HOME/Developer/llm/configs/ezh-matrix.example.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=False`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/Developer/llm/configs/ezh-matrix.example.json"
```

## Проверка окружения и веток

```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
