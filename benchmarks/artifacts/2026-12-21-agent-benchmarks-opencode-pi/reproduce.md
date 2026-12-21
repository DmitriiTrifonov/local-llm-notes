# Воспроизведение: агентские бенчмарки `opencode v2.6.4` vs `pi v1.5.2` (Agent Suite v1)

Стенд: Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory, macOS 26.6.
Строгий офлайн-режим: `127.0.0.1:8080`, `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`, `PI_OFFLINE=1`, `PI_TELEMETRY=0`, `OPENCODE_DISABLE_AUTOUPDATE=1`, `OPENCODE_DISABLE_LSP_DOWNLOAD=1`.

## Предварительные требования

- `opencode v2.6.4` (`/opt/homebrew/bin/opencode`)
- `pi v1.5.2` (`~/.local/bin/pi`)
- `python3` (stdlib only, без дополнительных пакетов)
- Настроенные бекенды из Цикла 1:
  - `Strata 0.1.85-metal` (коммит `1503ce9`) — см. [`engines/strata.md`](../../../engines/strata.md)
  - `mlx-lm` PR `#2140` (`0.32.3.dev33+g27402086c` / `mlx 0.33.0`) — см. [`engines/mlx-lm.md`](../../../engines/mlx-lm.md)
  - `llama.cpp 1.2.0` (`build 13368`, Homebrew) — см. [`engines/llama-cpp.md`](../../../engines/llama-cpp.md)

## 1. Запуск `Strata` и прогон `pi` + `opencode`

```bash
# Терминал 1: сервер Strata (только loopback)
STRATA_SRC="$HOME/.local/src/Strata"
WORK="$HOME/.local/share/strata-bench/qwen4-ud-q4_k_xl"
PYTHONPATH="${STRATA_SRC}/terminal:${STRATA_SRC}/engine/third_party/strata-gguf-py" \
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
  "$HOME/.venvs/mlx-lm/bin/python" -m serve.server \
  --engine strata \
  --config "${WORK}/strata-32k-int8-mac.json" \
  --tokenizer "${WORK}/pack-trunk40/tokenizer" \
  --offline --host 127.0.0.1 --port 8080

# Терминал 2: проверка loopback и прогоны
lsof -a -i -P -n -c strata -c Python | grep 8080
OUT="benchmarks/artifacts/2026-12-21-agent-benchmarks-opencode-pi"
python3 configs/bench-agent-suite.py --harness pi --backend strata --timeout 240 --out "${OUT}/strata-pi"
python3 configs/bench-agent-suite.py --harness opencode --backend strata --timeout 240 --out "${OUT}/strata-opencode"
```

## 2. Запуск `MLX` (`mlx_lm.server`) и прогон `pi` + `opencode`

Остановить `Strata` (`Ctrl+C`), затем:

```bash
# Терминал 1: сервер MLX (только loopback)
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 "$HOME/.venvs/mlx-lm/bin/mlx_lm.server" \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --host 127.0.0.1 --port 8080 --prompt-cache-size 4 --log-level INFO

# Терминал 2: проверка loopback и прогоны
lsof -a -i -P -n -c Python | grep 8080
OUT="benchmarks/artifacts/2026-12-21-agent-benchmarks-opencode-pi"
python3 configs/bench-agent-suite.py --harness pi --backend mlx --timeout 240 --out "${OUT}/mlx-pi"
python3 configs/bench-agent-suite.py --harness opencode --backend mlx --timeout 240 --out "${OUT}/mlx-opencode"
```

## 3. Запуск `llama.cpp` (`llama-server`) и прогон `pi` + `opencode`

Остановить `mlx_lm.server` (`Ctrl+C`), затем:

```bash
# Терминал 1: сервер llama.cpp (только loopback)
llama-server \
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics

# Терминал 2: проверка loopback и прогоны
lsof -a -i -P -n -c llama-server | grep 8080
OUT="benchmarks/artifacts/2026-12-21-agent-benchmarks-opencode-pi"
python3 configs/bench-agent-suite.py --harness pi --backend llama --timeout 240 --out "${OUT}/llama-pi"
python3 configs/bench-agent-suite.py --harness opencode --backend llama --timeout 240 --out "${OUT}/llama-opencode"
```

## 4. Проверка swap

```bash
sysctl vm.swapusage
```

Раннер [`configs/bench-agent-suite.py`](../../../configs/bench-agent-suite.py) автоматически снимает `vm.swapusage` до и после каждой задачи (`swap_delta_mb`) и сохраняет сырые потоки событий в `<run>/events/*.stdout.jsonl`.
