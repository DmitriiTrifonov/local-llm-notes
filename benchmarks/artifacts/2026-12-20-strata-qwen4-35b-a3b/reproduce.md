# Воспроизведение эксперимента: `Strata` (`0.1.85-metal`, коммит `1503ce9`) на `Qwen4-35B-A3B`

Точные команды сборки, подготовки модели, запуска сервера и снятия всех артефактов из этой папки (`32K` HTTP API + `128K` / `66.4K` NIAH).

## 1. Сборка Metal-движка (`q4_lite`)

```bash
brew install cmake ninja python@3.12

mkdir -p "$HOME/.local/src"
git clone https://github.com/Niko1221/Strata.git "$HOME/.local/src/Strata"
cd "$HOME/.local/src/Strata"
git checkout 1503ce9

cd "$HOME/.local/src/Strata/engine"
curl -fsSL "https://developer.apple.com/metal/cpp/files/metal-cpp_26.zip" -o third_party/metal-cpp_26.zip
echo "4df3c078b9aadcb516212e9cb03004cbc5ce9a3e9c068fa3144d021db585a3a4  third_party/metal-cpp_26.zip" | shasum -a 256 -c
rm -rf third_party/_metal_cpp third_party/metal-cpp
unzip -q third_party/metal-cpp_26.zip -d third_party/_metal_cpp
mv third_party/_metal_cpp/metal-cpp third_party/metal-cpp
rm -rf third_party/_metal_cpp

cmake -S metal -B build-metal-q4-lite -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_GEOMETRY=q4_lite \
  -DMETAL_CPP_DIR="$(pwd)/third_party/metal-cpp"
ninja -C build-metal-q4-lite strata
```

## 2. Офлайн-подготовка `UD-Q4_K_XL` (из кэша HF)

```bash
STRATA_SRC="$HOME/.local/src/Strata"
WORK="$HOME/.local/share/strata-bench/qwen4-ud-q4_k_xl"
SNAP=$(ls -d "$HOME/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/"* | head -n 1)
SHARD1="${SNAP}/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
SHARD2="${SNAP}/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf"
PY="$HOME/.venvs/mlx-lm/bin/python"

mkdir -p "${WORK}"
export PYTHONPATH="${STRATA_SRC}/engine/third_party/strata-gguf-py:${STRATA_SRC}/terminal"

"${PY}" "${STRATA_SRC}/terminal/tools/qwen4_split_gguf.py" --gguf "${SHARD1}" --out "${WORK}/trunk40.gguf"
"${PY}" "${STRATA_SRC}/terminal/tools/iq_pack.py" --gguf "${WORK}/trunk40.gguf" --out "${WORK}/pack-trunk40" --compat-bf16
"${PY}" "${STRATA_SRC}/terminal/tools/make_profile.py" --no-base --n-layer 40 --n-expert 256 --out "${WORK}/expert-profile.bin"
```

## 3. Генерация канонического Mac-конфига (`32K`) и прогон HTTP API

Запускать из корня репозитория заметок:

```bash
ART="benchmarks/artifacts/2026-12-20-strata-qwen4-35b-a3b"
STRATA_SRC="$HOME/.local/src/Strata"
WORK="$HOME/.local/share/strata-bench/qwen4-ud-q4_k_xl"
SNAP=$(ls -d "$HOME/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/"* | head -n 1)
SHARD2="${SNAP}/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf"
PY="$HOME/.venvs/mlx-lm/bin/python"

cat > "${WORK}/strata-32k-int8-mac.json" <<EOF
{
  "exe": "${STRATA_SRC}/engine/build-metal-q4-lite/strata",
  "arch": "qwen4exp_q4_lite",
  "model_name": "qwen4-35b-a3b-ud-q4_k_xl",
  "backend": "metal",
  "args": [
    "--pack", "${WORK}/pack-trunk40",
    "--native", "${WORK}/trunk40.gguf",
    "--native-dense-gguf", "${WORK}/trunk40.gguf",
    "--ple-gguf", "${SHARD2}",
    "--expert-profile", "${WORK}/expert-profile.bin",
    "--expert-cache", "64",
    "--prefill", "auto",
    "--max-context", "32768",
    "--kv", "int8",
    "--ple-io", "direct",
    "--spec", "2",
    "--mmap-experts"
  ],
  "env": {
    "STRATA_METAL_STREAM": "0",
    "STRATA_CACHE_MESSAGE_BOUNDARY": "1"
  }
}
EOF

PYTHONPATH="${STRATA_SRC}/terminal:${STRATA_SRC}/engine/third_party/strata-gguf-py" \
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
  "${PY}" -m serve.server \
  --engine strata \
  --config "${WORK}/strata-32k-int8-mac.json" \
  --tokenizer "${WORK}/pack-trunk40/tokenizer" \
  --offline \
  --host 127.0.0.1 \
  --port 8080 > "${ART}/strata-server-output.txt" 2>&1 &
SERVER_PID=$!
trap 'pkill -P "${SERVER_PID}" 2>/dev/null || true; kill "${SERVER_PID}" 2>/dev/null || true' EXIT

# Дождаться /health == 200
until [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/health)" = "200" ]; do sleep 1; done

CHILD_PID=$(pgrep -P "${SERVER_PID}" | head -n 1)
PIDS="${SERVER_PID},${CHILD_PID}"
{ echo "=== BEFORE ==="; ps -o pid,rss,comm -p "${PIDS}"; lsof -a -i -P -n -p "${PIDS}"; } > "${ART}/strata-procs-lsof.txt"

python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "Strata Metal (commit 1503ce9, q4_lite, UD-Q4_K_XL, --mmap-experts --expert-cache 64 --kv int8 --ple-io direct)" \
  --suite standard \
  --runs 3 \
  --max-tokens 128 \
  --temperature 0.0 \
  --server-pid "${SERVER_PID}" \
  --out-dir "${ART}"

{ echo "=== AFTER ==="; ps -o pid,rss,comm -p "${PIDS}"; lsof -a -i -P -n -p "${PIDS}"; } >> "${ART}/strata-procs-lsof.txt"
```

## 4. Тест длинного контекста `128K` / `66.4K` NIAH

Повторить конфиг выше с `"--max-context", "131072"` (`strata-128k-int8-mac.json`), запустить сервер и отправить 1 300-строчный синтетический архив (~66 382 токена, игла `718394` на позиции `30%`, `temperature=0.0`, `max_tokens=512`) в `POST http://127.0.0.1:8080/v1/chat/completions`, сверив ответ и `GET /metrics` (`gpu_mem_used`, `vram_free_mib`) + `sysctl vm.swapusage`.
