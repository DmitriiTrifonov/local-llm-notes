# Reproduce: `Ash-Eriga/Qwen4-35B-A3B-Thinkingless-GGUF` (`Q4_K_M`)

- **Дата:** 2026-12-27
- **Железо:** MacBook Pro (Apple M5 Pro, 18 CPU / 20 GPU, 48 GB Unified Memory)
- **Движок:** `llama.cpp 1.2.0` (`llama-server`, офлайн)
- **Модель:** `Ash-Eriga/Qwen4-35B-A3B-Thinkingless-GGUF` (`Qwen4-35B-A3B-Thinkingless-Q4_K_M.gguf`, `35 510 097 408` bytes / `33.07 GiB`)
- **Snapshot:** `4f624b20e33a5614135aa64fd6030f79f668e944`

## 1. Скачивание в кэш Hugging Face

```bash
hf download Ash-Eriga/Qwen4-35B-A3B-Thinkingless-GGUF \
  --include "Qwen4-35B-A3B-Thinkingless-Q4_K_M.gguf"
```

## 2. Запуск `llama-server` (строго офлайн)

```bash
export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1

MODEL_PATH="$HOME/.cache/huggingface/hub/models--Ash-Eriga--Qwen4-35B-A3B-Thinkingless-GGUF/snapshots/4f624b20e33a5614135aa64fd6030f79f668e944/Qwen4-35B-A3B-Thinkingless-Q4_K_M.gguf"

llama-server \
  -m "$MODEL_PATH" \
  --offline \
  --host 127.0.0.1 \
  --port 8080 \
  -ngl 99 \
  -c 65536 \
  -np 1 \
  -fa on \
  -ctk q8_0 \
  -ctv q8_0 \
  --no-mmproj \
  --metrics
```

## 3. Проверки офлайн-режима и памяти

```bash
curl -fsS http://127.0.0.1:8080/health
lsof -nP -iTCP:8080 -sTCP:LISTEN -a
sysctl vm.swapusage
```

## 4. Прогон стандартных бенчмарков

```bash
python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server-thinkingless-q4km" \
  --suite standard \
  --out-dir benchmarks/artifacts/2026-12-27-qwen4-thinkingless-q4km/http-api

python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server-thinkingless-q4km" \
  --max-tokens 4096 \
  --out-dir benchmarks/artifacts/2026-12-27-qwen4-thinkingless-q4km/eval-suite-v1

python3 configs/bench-agent-suite.py \
  --harness pi \
  --backend thinkingless-q4km \
  --base-url http://127.0.0.1:8080/v1 \
  --timeout 240 \
  --out benchmarks/artifacts/2026-12-27-qwen4-thinkingless-q4km/agent-suite-pi
```
