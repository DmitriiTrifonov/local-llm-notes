---
tool: "Strata (Niko1221/Strata)"
version: "0.1.85-metal (commit 1503ce9, 2026-12-19)"
os: "macOS 26.6"
date: 2026-12-20
tags: [engine, setup, strata, metal, moe, ssd-streaming]
---

# Strata (`Niko1221/Strata`)

Open-source (MIT) C++/Metal-движок, специализированный на MoE-моделях, стриминге N-gram/PLE-таблиц и экспертов с SSD, квантизации KV-кэша и встроенном n-gram lookup drafting. Тестируется на [MacBook Pro (Apple M5 Pro, 48 GB)](../hardware/macbook-pro-m5-pro-48gb.md).

## Аудит приватности и офлайна

- **Исходный код (`engine/src/`, `engine/metal/src/`, `terminal/serve/server.py`):** проверен на коммите `1503ce9` — в C++-движке и локальном HTTP-сервере нет телеметрии, аналитики, автообновлений и исходящих HTTP-клиентов (`serve/telemetry.py` читает только локальные аппаратные счётчики GPU/CPU).
- **Изоляция сети (`lsof -a -i -P -n -p <SERVER_PID>,<ENGINE_PID>`):** у `serve/server.py` открыт единственный сокет `TCP 127.0.0.1:8080 (LISTEN)`, у C++-бинарника `strata` — **0 сетевых сокетов** (общение через stdin/stdout pipe). Артефакт: [strata-procs-lsof.txt](../benchmarks/artifacts/2026-12-20-strata-qwen4-35b-a3b/strata-procs-lsof.txt).
- **Принцип установки:** собираем чистый Metal-бинарник из исходников без десктопного приложения и без механизма автообновлений.

---

## Пошаговая сборка и настройка с нуля (Apple Silicon Metal)

Исходники, окружение и подготовленные файлы вынесены за пределы репозитория заметок (`~/.local/src/Strata`, `~/.venvs/strata` или общий `~/.venvs/mlx-lm`, `~/.local/share/strata-bench/`).

### Шаг 1. Пререквизиты (macOS)

Нужны Xcode Command Line Tools (`clang++`), `cmake`, `ninja` и Python 3.12+:

```bash
xcode-select --install 2>/dev/null || true
brew install cmake ninja python@3.12
```

### Шаг 2. Клонирование исходников и фиксация коммита

```bash
mkdir -p "$HOME/.local/src"
git clone https://github.com/Niko1221/Strata.git "$HOME/.local/src/Strata"
cd "$HOME/.local/src/Strata"
# Точный протестированный коммит (2026-12-19, версия движка 0.1.85-metal)
git checkout 1503ce9
```

*(Если нужен быстрый shallow clone на свежий `main`: `git clone --depth 1 https://github.com/Niko1221/Strata.git "$HOME/.local/src/Strata"`.)*

### Шаг 3. Заголовки Apple `metal-cpp` (проверка SHA-256)

Для сборки Metal-ядер под macOS 26 SDK нужны официальные заголовочные файлы Apple `metal-cpp`:

```bash
cd "$HOME/.local/src/Strata/engine"
curl -fsSL "https://developer.apple.com/metal/cpp/files/metal-cpp_26.zip" -o third_party/metal-cpp_26.zip
echo "4df3c078b9aadcb516212e9cb03004cbc5ce9a3e9c068fa3144d021db585a3a4  third_party/metal-cpp_26.zip" | shasum -a 256 -c
rm -rf third_party/_metal_cpp third_party/metal-cpp
unzip -q third_party/metal-cpp_26.zip -d third_party/_metal_cpp
mv third_party/_metal_cpp/metal-cpp third_party/metal-cpp
rm -rf third_party/_metal_cpp
```

### Шаг 4. Сборка Metal-движка под `Qwen4-35B-A3B`

> [!NOTE]
> В `Strata` геометрия модели компилируется в бинарник флагом `-DSTRATA_GEOMETRY=<name>` (`flash_next` по умолчанию; для `Qwen4-35B-A3B` нужен **`q4_lite`**).

```bash
cd "$HOME/.local/src/Strata/engine"
cmake -S metal -B build-metal-q4-lite -G Ninja \
  -DCMAKE_BUILD_TYPE=Release \
  -DSTRATA_GEOMETRY=q4_lite \
  -DMETAL_CPP_DIR="$(pwd)/third_party/metal-cpp"
ninja -C build-metal-q4-lite strata

# Проверка собранного бинарника (~5.6 MB, на Apple M5 Pro собирается за ~18 секунд)
ls -lh build-metal-q4-lite/strata
./build-metal-q4-lite/strata --help | head -n 25
```

### Шаг 5. Python-окружение для утилит подготовки и HTTP-сервера `serve/server.py`

Можно использовать отдельное окружение `~/.venvs/strata` или уже существующее `~/.venvs/mlx-lm` (в обоих достаточно базовых пакетов для токенизатора и `server.py`):

```bash
# Если ставите с нуля без ~/.venvs/mlx-lm:
mkdir -p "$HOME/.venvs"
/opt/homebrew/bin/python3.12 -m venv "$HOME/.venvs/strata"
HF_HUB_DISABLE_TELEMETRY=1 "$HOME/.venvs/strata/bin/pip" install --upgrade pip \
  numpy jinja2 regex pyyaml tqdm tokenizers psutil
```

*(В нашем тесте использовался уже готовый `~/.venvs/mlx-lm/bin/python`, где `numpy`, `jinja2`, `regex`, `pyyaml`, `tqdm`, `tokenizers` уже установлены.)*

### Шаг 6. Офлайн-подготовка модели `Qwen4-35B-A3B-UD-Q4_K_XL`

Из уже скачанного в `~/.cache/huggingface/hub/` Unsloth GGUF (`shard 1` + `shard 2`) локально за ~25 секунд делается 40-блочный trunk без переквантизации экспертов и PLE-таблицы (требуется ~23 GB свободного места на SSD):

```bash
STRATA_SRC="$HOME/.local/src/Strata"
WORK="$HOME/.local/share/strata-bench/qwen4-ud-q4_k_xl"
SNAP=$(ls -d "$HOME/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/"* | head -n 1)
SHARD1="${SNAP}/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
PY="$HOME/.venvs/mlx-lm/bin/python"   # или "$HOME/.venvs/strata/bin/python"

mkdir -p "${WORK}"
export PYTHONPATH="${STRATA_SRC}/engine/third_party/strata-gguf-py:${STRATA_SRC}/terminal"

# 1. Byte-exact срез 40 слоёв (без blk.40 MTP) и сплит склеенных тензоров (~22 GB)
"${PY}" "${STRATA_SRC}/terminal/tools/qwen4_split_gguf.py" \
  --gguf "${SHARD1}" \
  --out "${WORK}/trunk40.gguf"

# 2. Упаковка dense-части (~772 MB) и извлечение токенизатора
"${PY}" "${STRATA_SRC}/terminal/tools/iq_pack.py" \
  --gguf "${WORK}/trunk40.gguf" \
  --out "${WORK}/pack-trunk40" \
  --compat-bf16

# 3. Генерация профиля экспертов (40 x 256, ~80 KB)
"${PY}" "${STRATA_SRC}/terminal/tools/make_profile.py" \
  --no-base --n-layer 40 --n-expert 256 \
  --out "${WORK}/expert-profile.bin"
```

### Шаг 7. Генерация канонического Mac-конфига (`32K` или `128K`)

```bash
STRATA_SRC="$HOME/.local/src/Strata"
WORK="$HOME/.local/share/strata-bench/qwen4-ud-q4_k_xl"
SNAP=$(ls -d "$HOME/.cache/huggingface/hub/models--unsloth--Qwen4-35B-A3B-GGUF/snapshots/"* | head -n 1)
SHARD2="${SNAP}/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00002-of-00002.gguf"

# Для 128K-контекста заменить "32768" на "131072"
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
```

### Шаг 8. Запуск сервера строго в офлайне (`127.0.0.1:8080`) и проверка сокетов

```bash
STRATA_SRC="$HOME/.local/src/Strata"
WORK="$HOME/.local/share/strata-bench/qwen4-ud-q4_k_xl"
PY="$HOME/.venvs/mlx-lm/bin/python"   # или "$HOME/.venvs/strata/bin/python"

PYTHONPATH="${STRATA_SRC}/terminal:${STRATA_SRC}/engine/third_party/strata-gguf-py" \
HF_HUB_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
  "${PY}" -m serve.server \
  --engine strata \
  --config "${WORK}/strata-32k-int8-mac.json" \
  --tokenizer "${WORK}/pack-trunk40/tokenizer" \
  --offline \
  --host 127.0.0.1 \
  --port 8080
```

Проверка готовности и отсутствия внешних соединений в другом терминале:

```bash
curl -s http://127.0.0.1:8080/health
lsof -a -i -P -n -p "$(pgrep -f 'serve.server --engine strata' | head -n 1)"
```

### Очистка временных подготовленных файлов (при необходимости)

```bash
# Освободит ~23 GB (исходный GGUF в ~/.cache/huggingface/hub/ останется нетронутым)
rm -rf "$HOME/.local/share/strata-bench"
```

---

## Ключевые флаги

- **`--mmap-experts --expert-cache 64`** — критически важные Mac-флаги из `terminal/strata_control/mac_fit.py`: отображают `trunk40.gguf` напрямую в Unified Memory без двойного копирования в CPU-арену + Metal.
- **`--ple-io direct`** — потоковое чтение 11.5 GB N-gram таблицы (`shard 2`) напрямую с SSD по 90-байтным строкам с ограниченным row-кэшем: экономит ~11 GB RAM и оставляет **9–11 GiB свободной Metal-памяти** даже при `--max-context 131072`.
- **`--kv int8`** — 8-битный KV-кэш (поддерживает также `fp16`, `k8v4`, `q4_0`).
- **`--spec 2`** — включает встроенный n-gram lookup drafting (ускоряет генерацию без дополнительной draft-модели).
- **`STRATA_CACHE_MESSAGE_BOUNDARY=1`** — включает чекпоинты prefix cache на границах длинных сообщений (`>= 8192` токенов).

## Типичные проблемы и решения (Troubleshooting)

- **Проблема:** `Strata` стартует 50+ секунд и загоняет macOS в 15–18 GB swap.
  - **Причина и решение:** использован PC-флаг `--expert-cache auto` без `--mmap-experts`, из-за чего в Unified Memory выделяются одновременно и CPU-арена (22 GB), и Metal-кэш. Заменить на `--mmap-experts --expert-cache 64 --prefill auto` — старт падает до `5s`, новый своп `0 MB`.
- **Проблема:** `cache_n = 0` на `Qwen4` при повторном 16K системном промпте.
  - **Причина и решение:** `chat_template.jinja` у `Qwen4` добавляет перед системным промптом служебный 13-токеновый turn `Reasoning effort is set to high.`, поэтому стандартный `prompt_cache_root` (`>= 2048`) останавливается на первом `<|im_start|>` (`i = 13`). Включить `STRATA_CACHE_MESSAGE_BOUNDARY=1` в `env` конфига — cache hit на `16K` поднимается до `99.8%` (`TTFT: 8.83s → 262 ms`).
- **Проблема:** `server.py: error: the model's tokenizer is missing`.
  - **Решение:** передавать `--tokenizer <WORK>/pack-trunk40/tokenizer` явно.

## Ссылки

- Сравнительный отчёт 3 движков (`llama.cpp` vs `MLX` vs `Strata`): [2026-12-20-strata-vs-llama-cpp-vs-mlx-qwen4-35b-a3b.md](../benchmarks/2026-12-20-strata-vs-llama-cpp-vs-mlx-qwen4-35b-a3b.md)
- Полный скрипт воспроизведения эксперимента: [reproduce.md](../benchmarks/artifacts/2026-12-20-strata-qwen4-35b-a3b/reproduce.md)
- Профиль железа: [macbook-pro-m5-pro-48gb.md](../hardware/macbook-pro-m5-pro-48gb.md)
- Репозиторий: https://github.com/Niko1221/Strata
