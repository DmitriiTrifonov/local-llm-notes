# Воспроизведение: HTTP API Baseline (`llama-server 1.2.0`)

- **Версия движка:** `llama.cpp 1.2.0` (build `13368`, commit `7b923e60a`)
- **Модель:** `unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL`

Запускать из корня репозитория заметок:

```bash
ART="benchmarks/artifacts/2026-12-20-llama-server-http-api-baseline"
mkdir -p "${ART}"

llama-server \
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 \
  --no-mmproj --metrics > "${ART}/llama-server-output.txt" 2>&1 &
SERVER_PID=$!
trap 'kill "${SERVER_PID}" 2>/dev/null || true' EXIT

until [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/health)" = "200" ]; do sleep 1; done

python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server 1.2.0 (q8_0 KV, -c 32768, -np 1, --no-mmproj)" \
  --suite standard --runs 3 --max-tokens 128 --temperature 0.0 \
  --server-pid "${SERVER_PID}" \
  --out-dir "${ART}"
```
