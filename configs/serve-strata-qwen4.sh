#!/usr/bin/env bash
# Переносимый офлайн-запуск Strata (Qwen4-35B-A3B) на 127.0.0.1:8080.
# Использование:
#   ./configs/serve-strata-qwen4.sh [PORT] [CONFIG_JSON]
set -euo pipefail

PORT="${1:-8080}"
STRATA_SRC="${STRATA_SRC:-$HOME/.local/src/Strata}"
WORK="${STRATA_WORK:-$HOME/.local/share/strata-bench/qwen4-ud-q4_k_xl}"
CONFIG_JSON="${2:-$WORK/strata-128k-int8-mac.json}"
TOKENIZER_DIR="${STRATA_TOKENIZER:-$WORK/pack-trunk40/tokenizer}"
PYTHON_BIN="${STRATA_PYTHON:-$HOME/.venvs/mlx-lm/bin/python}"

if [ ! -f "$CONFIG_JSON" ]; then
  echo "Ошибка: не найден конфиг $CONFIG_JSON" >&2
  echo "Инструкция сборки и подготовки: engines/strata.md" >&2
  exit 1
fi

export PYTHONPATH="${STRATA_SRC}/terminal:${STRATA_SRC}/engine/third_party/strata-gguf-py${PYTHONPATH:+:$PYTHONPATH}"
export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1
export STRATA_CACHE_MESSAGE_BOUNDARY=1

exec "$PYTHON_BIN" -m serve.server \
  --engine strata \
  --config "$CONFIG_JSON" \
  --tokenizer "$TOKENIZER_DIR" \
  --offline \
  --host 127.0.0.1 \
  --port "$PORT"
