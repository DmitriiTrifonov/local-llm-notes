# Reproduce: ezh RPC/ACP matrix (`ezh-task15-shortcuts-v2`)

- **Дата:** 2026-12-28
- **Манифест:** `$HOME/.gemini/antigravity-cli/brain/2ef48719-45d5-4975-adb4-3077fa8eaa74/scratch/ezh-matrix-task15.json`
- **Репозиторий:** `$HOME/Developer/ezh`
- **Порт:** `127.0.0.1:8080` (`manage_server=True`)

## Запуск

```bash
python3 configs/run-ezh-matrix.py --manifest "$HOME/.gemini/antigravity-cli/brain/2ef48719-45d5-4975-adb4-3077fa8eaa74/scratch/ezh-matrix-task15.json"
```

## Проверка окружения и веток

```bash
sysctl vm.swapusage
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
ezh ls
```
