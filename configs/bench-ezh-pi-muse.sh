#!/usr/bin/env bash
# Подготовка и запуск замера реальной задачи на Muse-Glimmer-1.5-30B (UD-Q6_K_XL / UD-Q4_K_XL + DFlash-2)
# через `ezh` + прозрачный RPC-шим `pi` (configs/bench-ezh-pi.py).
# Строго офлайн (127.0.0.1, HF_HUB_OFFLINE=1, PI_OFFLINE=1, PI_TELEMETRY=0).
#
# Использование:
#   ./configs/bench-ezh-pi-muse.sh [OPTIONS] [-- EZH_ARGS...]
#
# Опции:
#   --preset NAME      Пресет Muse: muse-q6 | muse-q4 (по умолчанию: muse-q6)
#   --topic NAME       Короткий slug для папки артефактов (по умолчанию: равен --preset)
#   --target DIR       Целевой проект для ezh (по умолчанию: текущий каталог)
#   --port PORT        Порт локального llama-server (по умолчанию: 8080)
#   --ctx TOKENS       Размер контекста -c для llama-server (по умолчанию: 65536)
#   --no-start         Не запускать/не трогать сервер (использовать уже запущенный)
#   --restart          Перезапустить сервер на выбранный пресет даже если порт занят
#   --stop-after       Остановить сервер через llm-ctl.sh после выхода из ezh
#   -h, --help         Показать справку
#
# Примеры:
#   ./configs/bench-ezh-pi-muse.sh --target "$HOME/Developer/ezh"
#   ./configs/bench-ezh-pi-muse.sh --preset muse-q4 --target "$HOME/Developer/ezh" --stop-after
#   ./configs/bench-ezh-pi-muse.sh --topic muse-q6-task2 --no-start --target "$PWD"
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
LLM_CTL="$SCRIPT_DIR/llm-ctl.sh"
BENCH_PY="$SCRIPT_DIR/bench-ezh-pi.py"

PRESET="muse-q6"
TOPIC=""
TARGET="$PWD"
PORT="8080"
CTX="65536"
NO_START=0
DO_RESTART=0
STOP_AFTER=0
EZH_ARGS=()

usage() {
  sed -n '2,23p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
  case "$1" in
    --preset)
      PRESET="${2:?Укажи пресет для --preset (muse-q6 | muse-q4)}"
      shift 2
      ;;
    --topic)
      TOPIC="${2:?Укажи значение для --topic}"
      shift 2
      ;;
    --target)
      TARGET="${2:?Укажи путь для --target}"
      shift 2
      ;;
    --port)
      PORT="${2:?Укажи порт для --port}"
      shift 2
      ;;
    --ctx)
      CTX="${2:?Укажи размер контекста для --ctx}"
      shift 2
      ;;
    --no-start)
      NO_START=1
      shift
      ;;
    --restart)
      DO_RESTART=1
      shift
      ;;
    --stop-after)
      STOP_AFTER=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      EZH_ARGS=("$@")
      break
      ;;
    *)
      echo "Неизвестный аргумент: $1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

case "$PRESET" in
  muse-q6|muse-q4) ;;
  *)
    echo "Ошибка: неподдерживаемый --preset '$PRESET' (доступны: muse-q6 | muse-q4)." >&2
    exit 1
    ;;
esac

if [ -z "$TOPIC" ]; then
  TOPIC="$PRESET"
fi

export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1
export PI_OFFLINE=1
export PI_TELEMETRY=0

# Подхват стандартных пользовательских путей, если скрипт запускается из минимального PATH
export PATH="$HOME/.local/bin:$HOME/go/bin:$PATH"

EZH_BIN="$(command -v ezh || true)"
PI_BIN="$(command -v pi || true)"
PYTHON_BIN="$(command -v python3 || true)"

if [ -z "$PYTHON_BIN" ]; then
  echo "Ошибка: не найден python3 в PATH." >&2
  exit 1
fi
if [ -z "$EZH_BIN" ]; then
  echo "Ошибка: не найден бинарник ezh в PATH (ожидался в PATH или \$HOME/go/bin)." >&2
  exit 1
fi
if [ -z "$PI_BIN" ]; then
  echo "Ошибка: не найден бинарник pi в PATH (ожидался в PATH или \$HOME/.local/bin)." >&2
  exit 1
fi
if [ ! -d "$TARGET" ]; then
  echo "Ошибка: целевой каталог не существует: $TARGET" >&2
  exit 1
fi

BASE_URL="http://127.0.0.1:$PORT/v1"
MODELS_URL="$BASE_URL/models"

# Проверка запущенного сервера / модели на порту
current_model() {
  curl -fsS --max-time 2 "$MODELS_URL" 2>/dev/null \
    | "$PYTHON_BIN" -c 'import json,sys; d=json.load(sys.stdin); print(d["data"][0].get("id","") if d.get("data") else "")' \
    2>/dev/null || true
}

MODEL_ID="$(current_model)"
STARTED_HERE=0

if [ "$NO_START" -eq 1 ]; then
  if [ -z "$MODEL_ID" ]; then
    echo "Ошибка: --no-start указан, но сервер на $BASE_URL не отвечает." >&2
    exit 1
  fi
  echo "[bench-muse] Использую уже запущенный сервер: $MODEL_ID"
elif [ "$DO_RESTART" -eq 1 ]; then
  echo "[bench-muse] Перезапускаю $PRESET на 127.0.0.1:$PORT (-c $CTX)..."
  "$LLM_CTL" restart "$PRESET" "$PORT" "$CTX"
  STARTED_HERE=1
  MODEL_ID="$(current_model)"
elif [ -n "$MODEL_ID" ]; then
  if [[ "$MODEL_ID" == *[Mm]use* ]]; then
    echo "[bench-muse] На $BASE_URL уже запущена Muse: $MODEL_ID"
  else
    echo "Ошибка: на порту $PORT уже запущена другая модель:" >&2
    echo "  $MODEL_ID" >&2
    echo "Перезапусти на Muse флагом --restart (или вручную: ./configs/llm-ctl.sh restart $PRESET $PORT $CTX)." >&2
    exit 1
  fi
else
  echo "[bench-muse] Запускаю $PRESET на 127.0.0.1:$PORT (-c $CTX)..."
  "$LLM_CTL" start "$PRESET" "$PORT" "$CTX"
  STARTED_HERE=1
  MODEL_ID="$(current_model)"
fi

if [ -z "$MODEL_ID" ]; then
  echo "Ошибка: не удалось получить model id из $MODELS_URL" >&2
  exit 1
fi

PI_VER="$("$PI_BIN" --version 2>/dev/null || echo 'unknown')"
echo "================================================================="
echo "  ezh + pi RPC бенчмарк на Muse-Glimmer-1.5-30B ($PRESET + DFlash-2)"
echo "================================================================="
echo "  topic:   $TOPIC"
echo "  target:  $TARGET"
echo "  server:  $BASE_URL"
echo "  model:   $MODEL_ID"
echo "  ezh:     $EZH_BIN"
echo "  pi:      $PI_BIN (v$PI_VER)"
echo "  swap:    $(sysctl -n vm.swapusage 2>/dev/null || echo 'n/a')"
echo "-----------------------------------------------------------------"
echo "  Перед первым промптом проверь:"
echo "   1) В ezh/pi выбрана локальная модель Muse с contextWindow=$CTX"
echo "   2) Если для проекта уже была живая сессия ezh — сделай ezh kill"
echo "================================================================="

CMD=(
  "$PYTHON_BIN" "$BENCH_PY"
  --topic "$TOPIC"
  --target "$TARGET"
  --base-url "$BASE_URL"
  --ezh-bin "$EZH_BIN"
  --pi-bin "$PI_BIN"
)
if [ ${#EZH_ARGS[@]} -gt 0 ]; then
  CMD+=(-- "${EZH_ARGS[@]}")
fi

RC=0
"${CMD[@]}" || RC=$?

echo ""
echo "[bench-muse] swap после выхода: $(sysctl -n vm.swapusage 2>/dev/null || echo 'n/a')"
echo "[bench-muse] listening-сокет на порту $PORT:"
lsof -nP -iTCP:"$PORT" -sTCP:LISTEN -a 2>/dev/null || echo "  (порт не слушается)"

if [ "$STOP_AFTER" -eq 1 ]; then
  echo "[bench-muse] Останавливаю сервер на порту $PORT (--stop-after)..."
  "$LLM_CTL" stop "$PORT"
elif [ "$STARTED_HERE" -eq 1 ]; then
  echo "[bench-muse] Сервер оставлен запущенным. Остановить: ./configs/llm-ctl.sh stop $PORT"
fi

echo "[bench-muse] Артефакты: $REPO_ROOT/benchmarks/artifacts/$(date +%Y-%m-%d)-ezh-pi-${TOPIC}*"
exit "$RC"
