# Воспроизведение: питание, CPU/GPU и температура лидеров (Apple M5 Pro, 48 GB)

- **Железо:** Apple M5 Pro (18 CPU: 6+6+6 / 20 GPU, Metal 4), 48 GB Unified Memory, `AC Power`
- **ОС:** macOS 26.6 (`25G72`)
- **Телеметрия (без `sudo`):** [configs/bench-power-telemetry.py](../../../configs/bench-power-telemetry.py) — Python stdlib + `ctypes`:
  - `libIOReport.dylib` (`Energy Model` → живой `GPU Energy` в `nJ`, `GPU Stats` → `GPUPH` active %, `CPU Stats` → `MCPU0/MCPU1/PCPU` active %)
  - `IOHIDEventSystemClient` (`PMU tdie*` avg/max °C, `NAND CH0 temp` °C, `gas gauge battery` °C)
  - `ioreg -r -c IOAccelerator -d 1` (`Device Utilization %`, `In use system memory`)
  - `sysctl -n vm.swapusage`, `ps -axo pid=,ppid=,rss=`, `lsof -nP -iTCP -sTCP:LISTEN -a`
- **Важное ограничение без `sudo`:** на macOS 26.6 (M5 Pro) без root-доступа (`sudo powermetrics`) счётчики `CPU Energy`, `GPU0`, `ANE0`, `DRAM0` в `IOReport` остаются замороженными. В реальном времени обновляется только **`GPU Energy` (`nJ`)**, активность GPU/CPU-кластеров и датчики температуры `IOHID`.

## Методика

1. Warmup: 1 короткий запрос (`max_tokens=16`, `temperature=0.0`), не входит в статистику.
2. `idle`: 3.0s без запросов (базовая мощность GPU и температура).
3. `decode`: 2× короткий промпт (`max_tokens=256`, `temperature=0.0`) — расчёт `GPU W avg/peak`, `J/tok`, `tok/s/W`.
4. `cooldown`: 2.0s.
5. `prefill`: 1× холодный уникальный лог-промпт (`~15–16K` tok для Qwen/Gemma, `~12K` tok для Muse-Glimmer из-за более компактной токенизации, `max_tokens=16`, `temperature=0.0`) — расчёт `pp t/s`, `GPU W avg/peak`, `J/1K prompt tok`.
6. Между моделями: остановка сервера, ожидание освобождения `:8080`, пауза охлаждения `8s`.

## Команды запуска каждого лидера

### 1. `llama-server 1.2.0` (`gemma4-26b-mtp`, `qwen4`, `muse-q6`, `gemma4-31b-mtp`)

```bash
# Пример для qwen4 (аналогично gemma4-26b-mtp | muse-q6 | gemma4-31b-mtp)
./configs/serve-llama-preset.sh qwen4 8080 32768 &
SERVER_PID=$!

python3 configs/bench-power-telemetry.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "Qwen4-35B-A3B (UD-Q4_K_XL) — llama-server 1.2.0" \
  --server-pid "$SERVER_PID" \
  --out-dir benchmarks/artifacts/2026-12-22-power-telemetry/qwen4-llama \
  --idle-s 3.0 --decode-tokens 256 --decode-runs 2 --prefill-tokens 16000 --prefill-runs 1
```

### 2. `Strata 0.1.85-metal` (`Qwen4-35B-A3B`)

```bash
./configs/serve-strata-qwen4.sh 8080 &
SERVER_PID=$!

python3 configs/bench-power-telemetry.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "Qwen4-35B-A3B (UD-Q4_K_XL, int8 KV, ple-io direct) — Strata 0.1.85-metal" \
  --server-pid "$SERVER_PID" \
  --out-dir benchmarks/artifacts/2026-12-22-power-telemetry/qwen4-strata \
  --idle-s 3.0 --decode-tokens 256 --decode-runs 2 --prefill-tokens 16000 --prefill-runs 1
```

### 3. `mlx_lm.server` (`Qwen4-35B-A3B-4bit-text`, PR `#2140`)

```bash
./configs/serve-mlx-qwen4.sh 8080 4 &
SERVER_PID=$!

python3 configs/bench-power-telemetry.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "Qwen4-35B-A3B (4bit-text) — mlx_lm.server (PR #2140)" \
  --model-name "mlx-community/Qwen4-35B-A3B-4bit-text" \
  --server-pid "$SERVER_PID" \
  --out-dir benchmarks/artifacts/2026-12-22-power-telemetry/qwen4-mlx \
  --idle-s 3.0 --decode-tokens 256 --decode-runs 2 --prefill-tokens 16000 --prefill-runs 1
```

### 4. `Strata 0.1.85-metal` SSD-стриминг (`Qwen3.8-Flash-Next Gyro-S`, `58.5 GB`)

```bash
STRATA_SRC="$HOME/.local/src/Strata"
GYRO_WORK="$HOME/.local/share/strata-bench/qwen3.8-flash-next-gyro-s"
PYTHONPATH="${STRATA_SRC}/terminal:${STRATA_SRC}/engine/third_party/strata-gguf-py" \
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
  "$HOME/.venvs/mlx-lm/bin/python" -m serve.server \
  --engine strata \
  --config "${GYRO_WORK}/strata-32k-stream-mac.json" \
  --tokenizer "${GYRO_WORK}/pack-gyro-s/tokenizer" \
  --offline --host 127.0.0.1 --port 8080 &
SERVER_PID=$!

python3 configs/bench-power-telemetry.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "Qwen3.8-Flash-Next Gyro-S (58.5 GB, STRATA_METAL_STREAM=1) — Strata 0.1.85-metal" \
  --server-pid "$SERVER_PID" \
  --out-dir benchmarks/artifacts/2026-12-22-power-telemetry/gyro-s-strata \
  --idle-s 3.0 --decode-tokens 256 --decode-runs 2 --prefill-tokens 16000 --prefill-runs 1
```

## Проверки приватности и памяти

```bash
lsof -nP -iTCP -sTCP:LISTEN -a -p "$SERVER_PID"
sysctl vm.swapusage
```

Для всех 7 прогонов: **`swap_delta_mb = 0.0`**, ровно **1 loopback-сокет (`127.0.0.1:8080`)**.
