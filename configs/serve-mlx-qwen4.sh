#!/usr/bin/env bash
# Переносимый офлайн-запуск mlx_lm.server (Qwen4-35B-A3B-4bit-text) на 127.0.0.1:8080.
# Использование:
#   ./configs/serve-mlx-qwen4.sh [PORT] [CACHE_SIZE]
# Примечание: для opencode лучше ограничивать CACHE_SIZE=1..2 (при 4 уходит в +2.2 GB swap).
set -euo pipefail

PORT="${1:-8080}"
CACHE_SIZE="${2:-4}"
MLX_BIN="${MLX_LM_SERVER:-$HOME/.venvs/mlx-lm/bin/mlx_lm.server}"
MODEL_ID="${MLX_MODEL:-mlx-community/Qwen4-35B-A3B-4bit-text}"

export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1

exec "$MLX_BIN" \
  --model "$MODEL_ID" \
  --host 127.0.0.1 \
  --port "$PORT" \
  --prompt-cache-size "$CACHE_SIZE" \
  --log-level INFO
