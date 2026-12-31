#!/usr/bin/env bash
# Переносимый офлайн-запуск llama-server (1.2.0+) с проверенными пресетами под 48 GB Unified Memory.
# Использование:
#   ./configs/serve-llama-preset.sh <preset> [PORT] [CTX]
# Пресеты:
#   qwen4          — Qwen4-35B-A3B UD-Q4_K_XL (дефолт на каждый день, 15/16, 6/6 pi)
#   qwen4-budget   — Qwen4-35B-A3B UD-Q4_K_XL (как Strata answer_room: --reasoning-budget 6144 при max_tokens 8192)
#   qwen4-low      — Qwen4-35B-A3B UD-Q4_K_XL (короткий thinking: low + budget 1024 + no-preserve)
#   qwen4-low-preserve — Qwen4-35B-A3B UD-Q4_K_XL (low + budget 4096 + preserve reasoning)
#   qwen4-nothink  — Qwen4-35B-A3B UD-Q4_K_XL (без thinking: --reasoning off + no-preserve)
#   qwen4-thinkingless — Qwen4-35B-A3B-Thinkingless Q4_K_M (WSP, 15/16 за 3m 18s)
#   muse-q6        — Muse-Glimmer-1.5-30B UD-Q6_K_XL + DFlash-2 (15/16, 0/102 tool errors)
#   muse-q4        — Muse-Glimmer-1.5-30B UD-Q4_K_XL + DFlash-2 (~18 GiB RSS, запас под 64K)
#   gemma4-26b-mtp — Gemma 4 26B-A4B-it UD-Q4_K_XL + MTP (лёгкий RSS, до ~95-101 t/s)
#   gemma4-31b-mtp — Gemma 4 31B-it UD-Q4_K_XL + MTP (dense, 13/16, 1 err в pi)
#   gpt-oss-20b    — gpt-oss-20b MXFP4 (11.3 GiB, 15/16, быстрый MoE)
#   occ-4b         — OCC-4B Q8_0 (4.6 GiB, agentic Qwen3.5-4B fine-tune)
#   nemotron-cascade-3 — Nemotron-Labs-Cascade-3-30B-A3B Q5_K_M (26.2 GiB, Mamba-2+MoE+Attn)
#   nemotron-cascade-3-budget — то же с --reasoning-budget 4096 (защита от overthinking)
set -euo pipefail

PRESET="${1:-qwen4}"
PORT="${2:-8080}"
CTX="${3:-65536}"
HF_HUB="${HF_HUB_CACHE:-$HOME/.cache/huggingface/hub}"

latest_file() {
  local pattern="$1"
  local found
  found=$(ls -t $pattern 2>/dev/null | head -n 1 || true)
  if [ -z "$found" ]; then
    echo "Ошибка: не найден файл по шаблону: $pattern" >&2
    exit 1
  fi
  echo "$found"
}

export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1

EXTRA_ARGS=()
MODEL_PATH=""

case "$PRESET" in
  qwen4)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/*/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf")"
    EXTRA_ARGS+=(--no-mmproj)
    ;;
  qwen4-budget)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/*/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf")"
    EXTRA_ARGS+=(--no-mmproj --reasoning-budget 6144)
    ;;
  qwen4-low)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/*/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf")"
    EXTRA_ARGS+=(--no-mmproj --reasoning-effort low --reasoning-budget 1024 --no-reasoning-preserve)
    ;;
  qwen4-low-preserve)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/*/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf")"
    EXTRA_ARGS+=(--no-mmproj --reasoning-effort low --reasoning-budget 4096)
    ;;
  qwen4-nothink)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/*/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf")"
    EXTRA_ARGS+=(--no-mmproj --reasoning off --no-reasoning-preserve)
    ;;
  qwen4-thinkingless)
    MODEL_PATH="$(latest_file "$HF_HUB/models--Ash-Eriga--Qwen4-35B-A3B-Thinkingless-GGUF/snapshots/*/Qwen4-35B-A3B-Thinkingless-Q4_K_M.gguf")"
    EXTRA_ARGS+=(--no-mmproj)
    ;;
  muse-q6)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--Muse-Glimmer-1.5-30B-GGUF/snapshots/*/Muse-Glimmer-1.5-30B-UD-Q6_K_XL.gguf")"
    DRAFT_PATH="$(latest_file "$HF_HUB/models--meta-models--Muse-Glimmer-1.5-30B-GGUF/snapshots/*/dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf")"
    EXTRA_ARGS+=(--model-draft "$DRAFT_PATH" --spec-type draft-dflash2 --spec-draft-n-max 15 -ngld 999)
    ;;
  muse-q4)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--Muse-Glimmer-1.5-30B-GGUF/snapshots/*/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf")"
    DRAFT_PATH="$(latest_file "$HF_HUB/models--meta-models--Muse-Glimmer-1.5-30B-GGUF/snapshots/*/dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf")"
    EXTRA_ARGS+=(--model-draft "$DRAFT_PATH" --spec-type draft-dflash2 --spec-draft-n-max 15 -ngld 999)
    ;;
  gemma4-26b-mtp)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--gemma-4-26B-A4B-it-GGUF/snapshots/*/gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf")"
    DRAFT_PATH="$(latest_file "$HF_HUB/models--unsloth--gemma-4-26B-A4B-it-GGUF/snapshots/*/mtp-gemma-4-26B-A4B-it.gguf")"
    EXTRA_ARGS+=(--no-mmproj --model-draft "$DRAFT_PATH" --spec-type draft-mtp -ngld 999)
    ;;
  gemma4-31b-mtp)
    MODEL_PATH="$(latest_file "$HF_HUB/models--unsloth--gemma-4-31B-it-GGUF/snapshots/*/gemma-4-31B-it-UD-Q4_K_XL.gguf")"
    DRAFT_PATH="$(latest_file "$HF_HUB/models--unsloth--gemma-4-31B-it-GGUF/snapshots/*/mtp-gemma-4-31B-it.gguf")"
    EXTRA_ARGS+=(--no-mmproj --model-draft "$DRAFT_PATH" --spec-type draft-mtp -ngld 999)
    ;;
  gpt-oss-20b)
    MODEL_PATH="$(latest_file "$HF_HUB/models--ggml-org--gpt-oss-20b-GGUF/snapshots/*/gpt-oss-20b-MXFP4.gguf")"
    ;;
  occ-4b)
    MODEL_PATH="$(latest_file "$HF_HUB/models--occ-ai--OCC-4B-GGUF/snapshots/*/OCC-4B-Q8_0.gguf")"
    EXTRA_ARGS+=(--no-mmproj)
    ;;
  nemotron-cascade-3)
    MODEL_PATH="$(latest_file "$HF_HUB/models--bartowski--Nemotron-Labs-Cascade-3-30B-A3B-GGUF/snapshots/*/Nemotron-Labs-Cascade-3-30B-A3B-Q5_K_M.gguf")"
    ;;
  nemotron-cascade-3-budget)
    MODEL_PATH="$(latest_file "$HF_HUB/models--bartowski--Nemotron-Labs-Cascade-3-30B-A3B-GGUF/snapshots/*/Nemotron-Labs-Cascade-3-30B-A3B-Q5_K_M.gguf")"
    EXTRA_ARGS+=(--reasoning-budget 4096)
    ;;
  *)
    echo "Неизвестный пресет: $PRESET" >&2
    echo "Доступные: qwen4 | qwen4-budget | qwen4-low | qwen4-low-preserve | qwen4-nothink | qwen4-thinkingless | muse-q6 | muse-q4 | gemma4-26b-mtp | gemma4-31b-mtp | gpt-oss-20b | occ-4b | nemotron-cascade-3 | nemotron-cascade-3-budget" >&2
    exit 1
    ;;
esac

exec llama-server \
  -m "$MODEL_PATH" \
  --offline \
  --host 127.0.0.1 \
  --port "$PORT" \
  -ngl 99 \
  -c "$CTX" \
  -np 1 \
  -fa on \
  -ctk q8_0 \
  -ctv q8_0 \
  --metrics \
  ${EXTRA_ARGS[@]+"${EXTRA_ARGS[@]}"}
