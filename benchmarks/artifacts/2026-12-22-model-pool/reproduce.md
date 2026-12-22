# Воспроизведение: пул моделей под 48 GB (`Gemma 4 26B-A4B-it`, `Gemma 4 31B-it`, `Inkling-2-Mini`)

- **Железо:** Apple M5 Pro (18 CPU / 20 GPU, Metal 4), 48 GB Unified Memory (`recommendedMaxWorkingSetSize = 40 200.90 MB`)
- **Движок:** `llama.cpp 1.2.0` (build `13368`, commit `7b923e60a`, Homebrew)
- **Окружение:** полностью офлайн (`--offline --host 127.0.0.1 --port 8080`)
- **Состояние пула:** все 4 модели (`Gemma 4 26B-A4B-it`, `Gemma 4 31B-it`, `Inkling-2-Mini`, `Qwen3.6-35B-A3B`) прогнаны (свободно `318 GiB`).

## 1. Загрузка моделей

```bash
hf download unsloth/gemma-4-26B-A4B-it-GGUF \
  gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf \
  mtp-gemma-4-26B-A4B-it.gguf

hf download unsloth/gemma-4-31B-it-GGUF \
  gemma-4-31B-it-UD-Q4_K_XL.gguf \
  mtp-gemma-4-31B-it.gguf

hf download ggml-org/Inkling-2-Mini-GGUF \
  Inkling-2-Mini-IQ4_NL.gguf

# Скачана для следующего захода:
hf download unsloth/Qwen3.6-35B-A3B-GGUF \
  Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf
```

Пути к скачанным снапшотам (заменить `<SNAP_*>` на актуальные хэши в `$HOME/.cache/huggingface/hub/`):

```bash
G26_DIR="$HOME/.cache/huggingface/hub/models--unsloth--gemma-4-26B-A4B-it-GGUF/snapshots/c099eb48e663fd284577b04978a94ffccb261841"
G31_DIR="$HOME/.cache/huggingface/hub/models--unsloth--gemma-4-31B-it-GGUF/snapshots/c1ac76e99d5513b141e8adde7288b85c3f9c32ec"
INK_DIR="$HOME/.cache/huggingface/hub/models--ggml-org--Inkling-2-Mini-GGUF/snapshots/0bdc580634ceac4c4d921f452777bf44228de9af"
Q36_DIR="$HOME/.cache/huggingface/hub/models--unsloth--Qwen3.6-35B-A3B-GGUF/snapshots/a483e9e6cbd595906af30beda3187c2663a1118c"
```

## 2. Запуск `llama-server` (строго офлайн)

```bash
ART="benchmarks/artifacts/2026-12-22-model-pool"

# Gemma 4 26B-A4B-it (UD-Q4_K_XL)
llama-server -m "$G26_DIR/gemma-4-26B-A4B-it-UD-Q4_K_XL.gguf" \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics

# Gemma 4 31B-it (UD-Q4_K_XL, без MTP)
llama-server -m "$G31_DIR/gemma-4-31B-it-UD-Q4_K_XL.gguf" \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics

# Gemma 4 31B-it (UD-Q4_K_XL + MTP drafter)
llama-server -m "$G31_DIR/gemma-4-31B-it-UD-Q4_K_XL.gguf" \
  --model-draft "$G31_DIR/mtp-gemma-4-31B-it.gguf" \
  --spec-type draft-mtp -ngld 999 \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics

# Inkling-2-Mini (IQ4_NL)
llama-server -m "$INK_DIR/Inkling-2-Mini-IQ4_NL.gguf" \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics

# Qwen3.6-35B-A3B (UD-Q4_K_XL)
llama-server -m "$Q36_DIR/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf" \
  --offline --host 127.0.0.1 --port 8080 \
  -ngl 99 -c 32768 -np 1 -fa on -ctk q8_0 -ctv q8_0 --no-mmproj --metrics
```

## 3. Единый прогон тестов

```bash
# Подставить SUBDIR (gemma-4-26b-a4b-ud-q4kxl, gemma-4-31b-ud-q4kxl-mtp, inkling-2-mini-iq4nl), LABEL и BACKEND_TAG
python3 configs/bench-http-api.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "$LABEL" \
  --suite standard --runs 2 --max-tokens 128 --temperature 0.0 \
  --server-pid "$SERVER_PID" \
  --out-dir "$ART/$SUBDIR/http"

python3 configs/eval-quality-suite.py \
  --base-url http://127.0.0.1:8080 \
  --engine-label "$LABEL" \
  --max-tokens 4096 --temperature 0.0 \
  --out-dir "$ART/$SUBDIR/eval"

python3 configs/bench-agent-suite.py \
  --harness pi --backend "$BACKEND_TAG" \
  --base-url http://127.0.0.1:8080/v1 \
  --timeout 240 \
  --out "$ART/$SUBDIR/agent-pi"
```

## 4. Проверки сети и свопа

```bash
lsof -nP -iTCP -sTCP:LISTEN -a -p "$SERVER_PID"
sysctl vm.swapusage
```
