# Воспроизведение: `Devstral Small 2 24B` (`UD-Q4_K_XL`) на `llama.cpp 1.2.0`

Стенд: Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory, macOS 26.6.
Строгий офлайн-режим: `127.0.0.1:8080`, `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`.

## 1. Подготовка модели

```bash
hf download unsloth/Devstral-Small-2-24B-Instruct-2512-GGUF \
  --include "Devstral-Small-2-24B-Instruct-2512-UD-Q4_K_XL.gguf"
```

## 2. `llama-bench` baseline

```bash
MODEL="$(ls -t "$HOME"/.cache/huggingface/hub/models--unsloth--Devstral-Small-2-24B-Instruct-2512-GGUF/snapshots/*/Devstral-Small-2-24B-Instruct-2512-UD-Q4_K_XL.gguf | head -n1)"
llama-bench -m "$MODEL" -p 512,4096 -n 128 -d 0,16384 -fa 1 -ctk q8_0 -ctv q8_0 -ngl 99 -r 2
```

## 3. HTTP API + `Eval Suite v1` + `Agent Suite v1 (pi)`

```bash
OUT="benchmarks/artifacts/2026-12-25-devstral-small-2-24b-q4"
MODEL="$(ls -t "$HOME"/.cache/huggingface/hub/models--unsloth--Devstral-Small-2-24B-Instruct-2512-GGUF/snapshots/*/Devstral-Small-2-24B-Instruct-2512-UD-Q4_K_XL.gguf | head -n1)"
mkdir -p "$OUT"
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1

llama-server -m "$MODEL" --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 65536 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics

# В другом терминале:
lsof -a -i -P -n -c llama-server | grep 8080 > "$OUT/server-lsof.txt"
python3 configs/bench-http-api.py --engine-label "Devstral Small 2 24B UD-Q4_K_XL (llama.cpp 1.2.0)" --suite standard --out-dir "$OUT/http-api"
python3 configs/eval-quality-suite.py --engine-label "Devstral Small 2 24B UD-Q4_K_XL (llama.cpp 1.2.0)" --out-dir "$OUT/eval-suite"
python3 configs/bench-agent-suite.py --harness pi --backend llama-devstral-small-2-24b-q4 --timeout 240 --out "$OUT/agent-pi"
```
