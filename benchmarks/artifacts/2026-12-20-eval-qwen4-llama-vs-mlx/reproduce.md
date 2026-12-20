# Воспроизведение: Eval Suite v1 (`UD-Q4_K_XL` vs `MLX 4bit-text`)

## 1. Самопроверка эталонов и верификаторов (без LLM)

```bash
python3 configs/eval-quality-suite.py --self-test
```

## 2. Прогон против `llama-server 1.2.0` (`UD-Q4_K_XL`)

```bash
ART="benchmarks/artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/llama-cpp"
mkdir -p "${ART}"

llama-server \
  -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_XL \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 \
  --no-mmproj > "${ART}/llama-server-output.txt" 2>&1 &
SERVER_PID=$!
trap 'kill "${SERVER_PID}" 2>/dev/null || true' EXIT

until [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/health)" = "200" ]; do sleep 1; done

python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server 1.2.0 — Qwen4-35B-A3B-UD-Q4_K_XL (q8_0 KV)" \
  --max-tokens 4096 --temperature 0.0 --out-dir "${ART}"
```

## 3. Прогон против `mlx_lm.server` (PR `#2140`, `4bit-text`)

```bash
ART="benchmarks/artifacts/2026-12-20-eval-qwen4-llama-vs-mlx/mlx-lm"
mkdir -p "${ART}"
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1

"$HOME/.venvs/mlx-lm/bin/mlx_lm.server" \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --host 127.0.0.1 --port 8080 --prompt-cache-size 4 --log-level INFO > "${ART}/mlx-lm-server-output.txt" 2>&1 &
SERVER_PID=$!
trap 'kill "${SERVER_PID}" 2>/dev/null || true' EXIT

until [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/v1/models)" = "200" ]; do sleep 1; done

python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --engine-label "mlx_lm.server PR #2140 — Qwen4-35B-A3B-4bit-text (mlx 0.33.0)" \
  --max-tokens 4096 --temperature 0.0 --out-dir "${ART}"
```
