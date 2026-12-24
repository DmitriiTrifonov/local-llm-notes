# Reproduce: ezh + pi RPC (`my-real-task`)

- **Дата:** 2026-12-24
- **Целевой каталог:** `$HOME/Developer/ezh`
- **Git:** `main` @ `119b03d`
- **Локальный API:** `http://127.0.0.1:8080/v1`
- **Модель:** `/Users/comanche_ak/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf`
- **n_ctx (из `/props`):** `65536`

## Запуск

```bash
# 1. Убедиться, что локальный сервер слушает http://127.0.0.1:8080/v1
curl -s http://127.0.0.1:8080/v1/models

# 2. Запустить ezh с прозрачным RPC-логгером pi
python3 configs/bench-ezh-pi.py --topic my-real-task --target "$HOME/Developer/ezh" --base-url http://127.0.0.1:8080/v1
```

Фактическая команда `ezh`:

```text
/Users/comanche_ak/go/bin/ezh
```

## Проверки

```bash
sysctl vm.swapusage
lsof -nP -iTCP -sTCP:LISTEN -a
```

## Артефакты в этой папке

- `rpc-meta.jsonl` — старт/завершение каждого вызова `pi`, `cwd`, `argv`, длительность, код выхода.
- `rpc-in.jsonl` — весь поток `ezh -> pi` с таймстемпами (`ts`, `rel_s`).
- `rpc-out.jsonl` — весь поток `pi -> ezh` с таймстемпами (`ts`, `rel_s`).
- `rpc-stderr.txt` — stderr процессов `pi` (если был).
- `server-lsof.txt` — снимок listening-сокета локального сервера.
- `git-diff-stat.txt` — `git diff --stat` после выхода из `ezh`.
- `summary.json` / `summary.md` — агрегированные метрики сессии.
