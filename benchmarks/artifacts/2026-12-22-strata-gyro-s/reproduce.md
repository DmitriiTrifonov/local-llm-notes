# Воспроизведение: `Strata` SSD-стриминг на `Qwen3.8-Flash-Next Gyro-S` (`58.5 GB`)

- **Железо:** Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory (`recommendedMaxWorkingSetSize = 40 200.90 MB`)
- **Движок:** `Strata 0.1.85-metal` (коммит `1503ce9`, геометрия `flash_next` по умолчанию)
- **Окружение:** полностью офлайн (`--offline --host 127.0.0.1 --port 8080`, `HF_HUB_OFFLINE=1`, `HF_HUB_DISABLE_TELEMETRY=1`)

## 1. Сборка Metal-бинарника под `flash_next`

```bash
cd "$HOME/.local/src/Strata/engine"
cmake -S metal -B build-metal-flash-next -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_GEOMETRY=flash_next \
  -DMETAL_CPP_DIR="$(pwd)/third_party/metal-cpp"
ninja -C build-metal-flash-next strata
```

## 2. Загрузка `Gyro-S` (`58.5 GB`) и подготовка pack (`1.5 GB`)

```bash
hf download agentionai/Qwen3.8-Flash-Next-Gyro-GGUF \
  Qwen3.8-Flash-Next-Gyro-S-TQ1_0.gguf

GYRO="$HOME/.cache/huggingface/hub/models--agentionai--Qwen3.8-Flash-Next-Gyro-GGUF/snapshots/fb2330c27fa946dceee90ed146ce02fac5f18790/Qwen3.8-Flash-Next-Gyro-S-TQ1_0.gguf"
WORK="$HOME/.local/share/strata-bench/qwen3.8-flash-next-gyro-s"
mkdir -p "$WORK"

PYTHONPATH="$HOME/.local/src/Strata/terminal:$HOME/.local/src/Strata/engine/third_party/strata-gguf-py" \
  "$HOME/.venvs/mlx-lm/bin/python" "$HOME/.local/src/Strata/terminal/tools/iq_pack.py" \
  --gguf "$GYRO" --out "$WORK/pack-gyro-s" --compat-bf16
```

## 3. Конфиг `strata-32k-stream-mac.json`

> [!WARNING]
> **Не** передавать `--spec 2` без скачанного MTP-файла и **не** задавать `--expert-cache 64` в режиме `STRATA_METAL_STREAM=1`: без MTP `--spec 2` падает в `SIGSEGV`.

```json
{
  "exe": "$HOME/.local/src/Strata/engine/build-metal-flash-next/strata",
  "arch": "qwen4exp",
  "model_name": "qwen3.8-flash-next-gyro-s",
  "backend": "metal",
  "args": [
    "--pack", "$HOME/.local/share/strata-bench/qwen3.8-flash-next-gyro-s/pack-gyro-s",
    "--native", "<PATH_TO_GYRO_S_GGUF>",
    "--native-dense-gguf", "<PATH_TO_GYRO_S_GGUF>",
    "--ple-gguf", "<PATH_TO_GYRO_S_GGUF>",
    "--prefill", "auto",
    "--max-context", "32768",
    "--kv", "int8",
    "--ple-io", "direct"
  ],
  "env": {
    "STRATA_METAL_STREAM": "1",
    "STRATA_METAL_PROMPT_CHUNK": "1024",
    "STRATA_CACHE_MESSAGE_BOUNDARY": "1"
  }
}
```

## 4. Запуск и замеры

```bash
PYTHONPATH="$HOME/.local/src/Strata/terminal:$HOME/.local/src/Strata/engine/third_party/strata-gguf-py" \
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
  "$HOME/.venvs/mlx-lm/bin/python" -m serve.server \
  --engine strata \
  --config "$WORK/strata-32k-stream-mac.json" \
  --tokenizer "$WORK/pack-gyro-s/tokenizer" \
  --offline --host 127.0.0.1 --port 8080

# В другом терминале:
ART="benchmarks/artifacts/2026-12-22-strata-gyro-s"
python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "Strata 0.1.85-metal — Qwen3.8-Flash-Next Gyro-S (STRATA_METAL_STREAM=1, no-spec, int8 KV, -c 32768)" \
  --suite standard --runs 2 --max-tokens 128 --temperature 0.0 \
  --server-pid "$SERVER_PID" \
  --out-dir "$ART/http-nospec"

python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "Strata 0.1.85-metal — Qwen3.8-Flash-Next Gyro-S (STRATA_METAL_STREAM=1, no-spec, int8 KV)" \
  --max-tokens 4096 --temperature 0.0 \
  --out-dir "$ART/eval"

python3 configs/bench-agent-suite.py \
  --harness pi --backend strata-gyro-s \
  --base-url http://127.0.0.1:8080/v1 \
  --timeout 240 \
  --out "$ART/agent-pi"
```

## 5. Проверка сети и свопа

```bash
lsof -nP -iTCP -sTCP:LISTEN -a -p "$SERVER_PID"
sysctl vm.swapusage
```
