#!/usr/bin/env bash
# Переносимый офлайн-запуск Strata SSD-стриминг (Qwen3.8-Flash-Next Gyro-S) на 127.0.0.1:8080.
# Использование:
#   ./configs/serve-strata-gyro-s.sh [PORT] [CONFIG_JSON]
set -euo pipefail

PORT="${1:-8080}"
STRATA_SRC="${STRATA_SRC:-$HOME/.local/src/Strata}"
WORK="${STRATA_GYRO_WORK:-$HOME/.local/share/strata-bench/qwen3.8-flash-next-gyro-s}"
CONFIG_JSON="${2:-$WORK/strata-64k-stream-mac.json}"
TOKENIZER_DIR="${STRATA_GYRO_TOKENIZER:-$WORK/pack-gyro-s/tokenizer}"
PYTHON_BIN="${STRATA_PYTHON:-$HOME/.venvs/mlx-lm/bin/python}"

if [ ! -f "$CONFIG_JSON" ]; then
  echo "Ошибка: не найден конфиг $CONFIG_JSON" >&2
  exit 1
fi

export PYTHONPATH="${STRATA_SRC}/terminal:${STRATA_SRC}/engine/third_party/strata-gguf-py${PYTHONPATH:+:$PYTHONPATH}"
export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1
export STRATA_METAL_STREAM=1
export STRATA_METAL_PROMPT_CHUNK=1024
export STRATA_CACHE_MESSAGE_BOUNDARY=1

exec "$PYTHON_BIN" -m serve.server \
  --engine strata \
  --config "$CONFIG_JSON" \
  --tokenizer "$TOKENIZER_DIR" \
  --offline \
  --host 127.0.0.1 \
  --port "$PORT"
