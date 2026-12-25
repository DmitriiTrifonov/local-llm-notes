# Воспроизведение: `gpt-oss-20b` (`MXFP4` + `EAGLE-3`) на `llama.cpp 1.2.0`

Стенд: Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory, macOS 26.6.
Строгий офлайн-режим: `127.0.0.1:8080`, `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`.

## 1. Подготовка модели

```bash
hf download ggml-org/gpt-oss-20b-GGUF \
  --include "gpt-oss-20b-MXFP4.gguf" \
  --include "eagle3-gpt-oss-20b-Q8_0.gguf"
```

## 2. `llama-bench` baseline

```bash
MODEL="$(ls -t "$HOME"/.cache/huggingface/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/*/gpt-oss-20b-MXFP4.gguf | head -n1)"
llama-bench -m "$MODEL" -p 512,4096 -n 128 -d 0,16384 -fa 1 -ctk q8_0 -ctv q8_0 -ngl 99 -r 2
```

## 3. HTTP API + `Eval Suite v1` + `Agent Suite v1 (pi)`

```bash
OUT="benchmarks/artifacts/2026-12-25-gpt-oss-20b-mxfp4"
MODEL="$(ls -t "$HOME"/.cache/huggingface/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/*/gpt-oss-20b-MXFP4.gguf | head -n1)"
mkdir -p "$OUT"
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1

llama-server -m "$MODEL" --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 65536 -np 1 -fa on -ctk q8_0 -ctv q8_0 --metrics

# В другом терминале:
lsof -a -i -P -n -c llama-server | grep 8080 > "$OUT/server-lsof.txt"
python3 configs/bench-http-api.py --engine-label "gpt-oss-20b MXFP4 (llama.cpp 1.2.0)" --suite standard --out-dir "$OUT/http-api"
python3 configs/eval-quality-suite.py --engine-label "gpt-oss-20b MXFP4 (llama.cpp 1.2.0)" --out-dir "$OUT/eval-suite"
python3 configs/bench-agent-suite.py --harness pi --backend llama-gpt-oss-20b-mxfp4 --timeout 240 --out "$OUT/agent-pi"
```

## 4. Проверка `-md eagle3-gpt-oss-20b-Q8_0.gguf -ngld 999`

```bash
DRAFT="$(ls -t "$HOME"/.cache/huggingface/hub/models--ggml-org--gpt-oss-20b-GGUF/snapshots/*/eagle3-gpt-oss-20b-Q8_0.gguf | head -n1)"
llama-server -m "$MODEL" -md "$DRAFT" -ngld 999 --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 65536 -np 1 -fa on -ctk q8_0 -ctv q8_0 --metrics
python3 configs/bench-http-api.py --engine-label "gpt-oss-20b MXFP4 + EAGLE-3 (llama.cpp 1.2.0)" --suite standard --out-dir "$OUT/http-api-eagle3"
```
