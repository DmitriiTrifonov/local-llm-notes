# Reproduce: A/B замер `UD3.5` `Qwen4-35B-A3B UD-Q4_K_XL` (`llama-server 1.2.0`)

- **Дата:** 2026-12-29
- **Ревизия HF:** `unsloth/Qwen4-35B-A3B-GGUF` @ `b068eeccbecff93347583944ec4d42bca763b8ce`
- **Базовая ревизия (2026-12-20):** `3260a77d6f04ad2a5b227b1915b6a1d148140fad`

## Команды

```bash
# 1. Скачать только UD-Q4_K_XL (шард 2 переиспользуется из кэша, ~23.4 GiB)
hf download unsloth/Qwen4-35B-A3B-GGUF \
  --revision b068eeccbecff93347583944ec4d42bca763b8ce \
  --include "UD-Q4_K_XL/*"

# 2. Запустить llama-server строго офлайн
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
MODEL="$HOME/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/b068eeccbecff93347583944ec4d42bca763b8ce/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"

llama-server \
  -m "$MODEL" \
  --offline \
  --host 127.0.0.1 \
  --port 8080 \
  -ngl 99 \
  -c 32768 \
  -np 1 \
  -fa on \
  -ctk q8_0 -ctv q8_0 \
  --no-mmproj \
  --metrics &
SRV_PID=$!

# 3. Проверки офлайн и swap
lsof -a -i -P -n -p "$SRV_PID"
sysctl vm.swapusage

# 4. HTTP API и Eval Suite v1
python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server 1.2.0 (UD3.5 UD-Q4_K_XL, q8_0 KV, -c 32768, -np 1, --no-mmproj)" \
  --suite standard --runs 3 --max-tokens 128 --temperature 0.0 \
  --server-pid "$SRV_PID" \
  --out-dir benchmarks/artifacts/2026-12-29-qwen4-ud35-q4kxl/http

python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server 1.2.0 (UD3.5 UD-Q4_K_XL)" \
  --max-tokens 4096 --temperature 0.0 \
  --out-dir benchmarks/artifacts/2026-12-29-qwen4-ud35-q4kxl/eval

kill "$SRV_PID"
```
