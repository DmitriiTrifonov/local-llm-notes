# Воспроизведение: `MLX` (`mlx-lm` PR `#2140` / `mlx 0.33.0`) на `Qwen4-35B-A3B-4bit-text`

- **Версии:** `mlx 0.33.0`, `mlx-metal 0.33.0`, `mlx-lm 0.32.3.dev33+g27402086c` (коммит `27402086c3bb87b3cdcf0a1a88ea14c33b017854`, PR `#2140`)
- **Модель:** `mlx-community/Qwen4-35B-A3B-4bit-text` (ревизия `a273992c21ffb7ce7fdfd67c360a6497d5bb364f`)

## 1. Установка окружения и одноразовое скачивание модели

```bash
mkdir -p "$HOME/.venvs"
/opt/homebrew/bin/python3.12 -m venv "$HOME/.venvs/mlx-lm"
HF_HUB_DISABLE_TELEMETRY=1 "$HOME/.venvs/mlx-lm/bin/pip" install --upgrade pip mlx-lm
HF_HUB_DISABLE_TELEMETRY=1 "$HOME/.venvs/mlx-lm/bin/pip" install --no-deps --force-reinstall \
  "git+https://github.com/ml-explore/mlx-lm.git@27402086c3bb87b3cdcf0a1a88ea14c33b017854"

HF_HUB_DISABLE_TELEMETRY=1 "$HOME/.venvs/mlx-lm/bin/hf" download mlx-community/Qwen4-35B-A3B-4bit-text
```

## 2. Микро-бенчмарк `mlx_lm.benchmark` (строгий офлайн)

```bash
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1
for p in 512 2048 4096 16384 32768; do
  n=3; [ "$p" = "32768" ] && n=2
  "$HOME/.venvs/mlx-lm/bin/mlx_lm.benchmark" \
    --model mlx-community/Qwen4-35B-A3B-4bit-text -p "${p}" -g 128 -n "${n}"
done
```

## 3. HTTP API бенчмарк (`mlx_lm.server` + `configs/bench-http-api.py`)

```bash
ART="benchmarks/artifacts/2026-12-20-mlx-lm-qwen4-35b-a3b"
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1

"$HOME/.venvs/mlx-lm/bin/mlx_lm.server" \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --host 127.0.0.1 --port 8080 --log-level INFO > "${ART}/mlx-lm-server-output.txt" 2>&1 &
SERVER_PID=$!
trap 'kill "${SERVER_PID}" 2>/dev/null || true' EXIT

until [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/v1/models)" = "200" ]; do sleep 1; done

python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --model mlx-community/Qwen4-35B-A3B-4bit-text \
  --engine-label "mlx_lm.server 0.32.3.dev33+g27402086c (PR #2140, mlx 0.33.0, 4bit-text)" \
  --suite standard --runs 3 --max-tokens 128 --temperature 0.0 \
  --server-pid "${SERVER_PID}" \
  --out-dir "${ART}"
```
