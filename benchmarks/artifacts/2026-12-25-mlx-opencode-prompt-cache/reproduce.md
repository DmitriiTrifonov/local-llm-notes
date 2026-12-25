# Воспроизведение: контрольный прогон `MLX + opencode` (`--prompt-cache-size 1` vs `2` vs `4`)

Стенд: Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory, macOS 26.6.
Строгий офлайн-режим: `127.0.0.1:8080`, `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`, `OPENCODE_DISABLE_AUTOUPDATE=1`, `OPENCODE_DISABLE_LSP_DOWNLOAD=1`.

## Предварительные требования

- `opencode v2.6.4`
- `mlx-lm` PR `#2140` (`~/.venvs/mlx-lm/bin/mlx_lm.server`)
- Модель в локальном кэше: `mlx-community/Qwen4-35B-A3B-4bit-text`

## Запуск `cache=1` и `cache=2`

```bash
OUT="benchmarks/artifacts/2026-12-25-mlx-opencode-prompt-cache"
mkdir -p "$OUT"

# 1. --prompt-cache-size 1
./configs/llm-ctl.sh stop 8080
./configs/llm-ctl.sh start mlx 8080 1
lsof -a -i -P -n -c Python | grep 8080 > "${OUT}/mlx-cache1-lsof.txt"
sysctl vm.swapusage > "${OUT}/mlx-cache1-swap-before.txt"
python3 configs/bench-agent-suite.py \
  --harness opencode --backend mlx-cache1 --timeout 240 --out "${OUT}/cache-1"
sysctl vm.swapusage > "${OUT}/mlx-cache1-swap-after.txt"

# 2. --prompt-cache-size 2
./configs/llm-ctl.sh stop 8080
./configs/llm-ctl.sh start mlx 8080 2
lsof -a -i -P -n -c Python | grep 8080 > "${OUT}/mlx-cache2-lsof.txt"
sysctl vm.swapusage > "${OUT}/mlx-cache2-swap-before.txt"
python3 configs/bench-agent-suite.py \
  --harness opencode --backend mlx-cache2 --timeout 240 --out "${OUT}/cache-2"
sysctl vm.swapusage > "${OUT}/mlx-cache2-swap-after.txt"

./configs/llm-ctl.sh stop 8080
```

Baseline `--prompt-cache-size 4`: см. [`../2026-12-21-agent-benchmarks-opencode-pi/mlx-opencode/`](../2026-12-21-agent-benchmarks-opencode-pi/mlx-opencode/).
