# Воспроизведение: `meta-models/Muse-Glimmer-1.5-30B` (GGUF + DFlash-2)

- **Железо:** Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory (`recommendedMaxWorkingSetSize = 40 200.90 MB`)
- **Движок:** `llama.cpp 1.2.0` (build `13368`, commit `7b923e60a`, Homebrew)
- **Окружение:** полностью офлайн (`--offline --host 127.0.0.1 --port 8080`)

## 1. Загрузка моделей

```bash
hf download meta-models/Muse-Glimmer-1.5-30B-GGUF \
  Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf \
  dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf

hf download unsloth/Muse-Glimmer-1.5-30B-GGUF \
  Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf \
  Muse-Glimmer-1.5-30B-UD-Q6_K_XL.gguf
```

Пути к скачанным снапшотам (заменить `<SNAP_*>` на актуальные хэши в `$HOME/.cache/huggingface/hub/`):

```bash
META_DIR="$HOME/.cache/huggingface/hub/models--meta-models--Muse-Glimmer-1.5-30B-GGUF/snapshots/916bf4e6737f6e99751310a7d4c569f21da516aa"
UNSLOTH_DIR="$HOME/.cache/huggingface/hub/models--unsloth--Muse-Glimmer-1.5-30B-GGUF/snapshots/3fd47b689ebdc2e160b537717cae869a85e1811a"

INT4="$META_DIR/Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf"
DRAFT="$META_DIR/dflash-Muse-Glimmer-1.5-30B-INT4-Q4_K.gguf"
Q4XL="$UNSLOTH_DIR/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf"
Q6XL="$UNSLOTH_DIR/Muse-Glimmer-1.5-30B-UD-Q6_K_XL.gguf"
```

## 2. `llama-bench` (без drafter)

```bash
ART="benchmarks/artifacts/2026-12-21-muse-glimmer-1.5-30b"
mkdir -p "$ART"

llama-bench -m "$INT4" -ngl 99 -fa 1 -ctk f16 -ctv f16 -p 512 -n 128 -d 0,4096,16384 -r 2 2>&1 | tee "$ART/llama-bench-int4-q4k.txt"
llama-bench -m "$Q4XL" -ngl 99 -fa 1 -ctk f16 -ctv f16 -p 512 -n 128 -d 0,4096,16384 -r 2 2>&1 | tee "$ART/llama-bench-ud-q4kxl.txt"
llama-bench -m "$Q6XL" -ngl 99 -fa 1 -ctk f16 -ctv f16 -p 512 -n 128 -d 0,4096,16384 -r 2 2>&1 | tee "$ART/llama-bench-ud-q6kxl.txt"
```

## 3. HTTP API (`bench-http-api.py`, без drafter vs DFlash-2)

```bash
# Без drafter (baseline)
llama-server -m "$INT4" \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 \
  --metrics > "$ART/http-int4-q4k-nodraft/llama-server-output.txt" 2>&1 &
SERVER_PID=$!

# С DFlash-2 (подставить $INT4, $Q4XL или $Q6XL)
llama-server -m "$Q6XL" \
  --model-draft "$DRAFT" \
  --spec-type draft-dflash2 --spec-draft-n-max 15 -ngld 999 \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 \
  --metrics > "$ART/http-ud-q6kxl-dflash/llama-server-output.txt" 2>&1 &
SERVER_PID=$!

# Проверка готовности и прогон
until [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/health)" = "200" ]; do sleep 1; done
python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server 1.2.0 (UD-Q6_K_XL + DFlash-2 n=15, q8_0 KV, -c 32768)" \
  --suite quick --runs 2 --max-tokens 128 --temperature 0.0 \
  --server-pid "$SERVER_PID" \
  --out-dir "$ART/http-ud-q6kxl-dflash"
```

## 4. `Eval Suite v1` (16 задач) и `Agent Suite v1` (`pi`, 6 задач)

```bash
# Eval Suite v1 (запустить на нужном $INT4 или $Q6XL + $DRAFT)
python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "llama-server 1.2.0 — Muse-Glimmer-1.5-30B-UD-Q6_K_XL + DFlash-2 (q8_0 KV)" \
  --max-tokens 4096 --temperature 0.0 \
  --out-dir "$ART/eval-ud-q6kxl-dflash"

# Agent Suite v1 (pi v1.5.2, timeout 240s)
python3 configs/bench-agent-suite.py \
  --harness pi --backend llama-muse-q6 \
  --base-url http://127.0.0.1:8080/v1 \
  --timeout 240 \
  --out "$ART/agent-pi-ud-q6kxl-dflash"

# Agent Suite v1 (opencode v2.6.4, timeout 480s)
python3 configs/bench-agent-suite.py \
  --harness opencode --backend llama-muse-q6 \
  --base-url http://127.0.0.1:8080/v1 \
  --timeout 480 \
  --out "$ART/agent-opencode-ud-q6kxl-dflash"
```

## 5. Проверка сети и свопа

```bash
lsof -nP -iTCP -sTCP:LISTEN -a -p "$SERVER_PID"
sysctl vm.swapusage
```
