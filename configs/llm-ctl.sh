#!/usr/bin/env bash
# Управление локальными офлайн LLM-серверами: start / stop / restart / log / status.
# Логи и PID-файлы хранятся вне репозитория: ${LLM_STATE_DIR:-$HOME/.local/state/local-llm}.
#
# Использование:
#   ./configs/llm-ctl.sh start <target> [PORT] [ARG]
#   ./configs/llm-ctl.sh stop [PORT]
#   ./configs/llm-ctl.sh restart [target] [PORT] [ARG]
#   ./configs/llm-ctl.sh log [PORT] [LINES]
#   ./configs/llm-ctl.sh status [PORT]
#
# Targets:
#   qwen4 | qwen4-low | qwen4-nothink | muse-q6 | muse-q4 | gemma4-26b-mtp | gemma4-31b-mtp  (ARG = CTX, по умолчанию 65536)
#   strata                                              (ARG = путь к CONFIG_JSON)
#   mlx                                                 (ARG = CACHE_SIZE, по умолчанию 2)
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE_DIR="${LLM_STATE_DIR:-${XDG_STATE_HOME:-$HOME/.local/state}/local-llm}"
mkdir -p "$STATE_DIR"

usage() {
  cat <<'EOF'
Использование:
  ./configs/llm-ctl.sh start <target> [PORT] [ARG]
  ./configs/llm-ctl.sh stop [PORT]
  ./configs/llm-ctl.sh restart [target] [PORT] [ARG]
  ./configs/llm-ctl.sh log [PORT] [LINES]
  ./configs/llm-ctl.sh status [PORT]

Targets:
  qwen4 | qwen4-budget | qwen4-low | qwen4-low-preserve | qwen4-nothink | qwen4-thinkingless | muse-q6 | muse-q4 | gemma4-26b-mtp | gemma4-31b-mtp | gpt-oss-20b | occ-4b | nemotron-cascade-3 | nemotron-cascade-3-budget   (ARG = CTX, default: 65536)
  strata | strata-gyro-s                               (ARG = CONFIG_JSON)
  mlx                                                  (ARG = CACHE_SIZE, default: 2)

Примеры:
  ./configs/llm-ctl.sh start qwen4
  ./configs/llm-ctl.sh start qwen4 8080 65536
  ./configs/llm-ctl.sh start strata 8080
  ./configs/llm-ctl.sh log
  ./configs/llm-ctl.sh restart
  ./configs/llm-ctl.sh stop
EOF
}

pid_file()  { echo "$STATE_DIR/server-$1.pid"; }
meta_file() { echo "$STATE_DIR/server-$1.meta"; }
log_file()  { echo "$STATE_DIR/server-$1.log"; }

is_pid_running() {
  local pid="$1"
  [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null
}

read_pid() {
  local pf
  pf="$(pid_file "$1")"
  if [ -f "$pf" ]; then
    cat "$pf"
  fi
}

build_cmd() {
  local target="$1"
  local port="$2"
  local arg="${3:-}"
  case "$target" in
    qwen4|qwen4-budget|qwen4-low|qwen4-low-preserve|qwen4-nothink|qwen4-thinkingless|muse-q6|muse-q4|gemma4-26b-mtp|gemma4-31b-mtp|gpt-oss-20b|occ-4b|nemotron-cascade-3|nemotron-cascade-3-budget)
      local ctx="${arg:-65536}"
      echo "$SCRIPT_DIR/serve-llama-preset.sh" "$target" "$port" "$ctx"
      ;;
    strata-gyro-s)
      if [ -n "$arg" ]; then
        echo "$SCRIPT_DIR/serve-strata-gyro-s.sh" "$port" "$arg"
      else
        echo "$SCRIPT_DIR/serve-strata-gyro-s.sh" "$port"
      fi
      ;;
    strata)
      if [ -n "$arg" ]; then
        echo "$SCRIPT_DIR/serve-strata-qwen4.sh" "$port" "$arg"
      else
        echo "$SCRIPT_DIR/serve-strata-qwen4.sh" "$port"
      fi
      ;;
    mlx)
      local cache="${arg:-2}"
      echo "$SCRIPT_DIR/serve-mlx-qwen4.sh" "$port" "$cache"
      ;;
    *)
      echo "Ошибка: неизвестный target '$target'" >&2
      echo "Доступные: qwen4 | qwen4-low | qwen4-nothink | muse-q6 | muse-q4 | gemma4-26b-mtp | gemma4-31b-mtp | strata | mlx" >&2
      exit 1
      ;;
  esac
}

wait_ready() {
  local port="$1"
  local pid="$2"
  local lf
  lf="$(log_file "$port")"
  local url_health="http://127.0.0.1:$port/health"
  local url_models="http://127.0.0.1:$port/v1/models"

  local i
  for i in $(seq 1 45); do
    if ! is_pid_running "$pid"; then
      echo "Ошибка: процесс (PID $pid) завершился во время старта. Последние строки лога:" >&2
      tail -n 30 "$lf" >&2 || true
      rm -f "$(pid_file "$port")"
      exit 1
    fi
    if curl -fsS "$url_health" >/dev/null 2>&1 || curl -fsS "$url_models" >/dev/null 2>&1; then
      echo "Готово: http://127.0.0.1:$port (PID $pid)"
      return 0
    fi
    sleep 1
  done
  echo "Предупреждение: сервер запущен (PID $pid), но ещё не ответил за 45s. Смотри: $0 log $port" >&2
}

cmd_start() {
  local target="${1:-}"
  if [ -z "$target" ]; then
    echo "Ошибка: укажи target (например: $0 start qwen4)" >&2
    exit 1
  fi
  local port="${2:-8080}"
  local arg="${3:-}"

  local existing_pid
  existing_pid="$(read_pid "$port")"
  if is_pid_running "$existing_pid"; then
    echo "Сервер на порту $port уже запущен (PID $existing_pid). Сначала: $0 stop $port (или restart)." >&2
    exit 1
  fi
  rm -f "$(pid_file "$port")"

  if lsof -nP -iTCP:"$port" -sTCP:LISTEN -t >/dev/null 2>&1; then
    echo "Ошибка: порт $port уже занят другим процессом:" >&2
    lsof -nP -iTCP:"$port" -sTCP:LISTEN >&2 || true
    exit 1
  fi

  local -a launch_cmd
  read -r -a launch_cmd <<< "$(build_cmd "$target" "$port" "$arg")"
  local lf pf mf
  lf="$(log_file "$port")"
  pf="$(pid_file "$port")"
  mf="$(meta_file "$port")"

  {
    echo ""
    echo "=== [$(date '+%Y-%m-%d %H:%M:%S')] start target=$target port=$port arg=${arg:-default} ==="
  } >> "$lf"

  export HF_HUB_OFFLINE=1
  export HF_HUB_DISABLE_TELEMETRY=1

  nohup "${launch_cmd[@]}" </dev/null >>"$lf" 2>&1 &
  local pid=$!
  echo "$pid" > "$pf"

  {
    echo "TARGET=$target"
    echo "PORT=$port"
    echo "ARG=$arg"
  } > "$mf"

  echo "Запускаю $target на 127.0.0.1:$port (PID $pid), лог: $lf"
  wait_ready "$port" "$pid"
}

cmd_stop() {
  local port="${1:-8080}"
  local pf pid
  pf="$(pid_file "$port")"
  pid="$(read_pid "$port")"

  if [ -z "$pid" ] || ! is_pid_running "$pid"; then
    rm -f "$pf"
    if lsof -nP -iTCP:"$port" -sTCP:LISTEN -t >/dev/null 2>&1; then
      echo "В $pf нет живого PID, но порт $port занят:" >&2
      lsof -nP -iTCP:"$port" -sTCP:LISTEN >&2 || true
      exit 1
    fi
    echo "Сервер на порту $port не запущен."
    return 0
  fi

  echo "Останавливаю PID $pid (порт $port)..."
  kill -TERM "$pid" 2>/dev/null || true
  local i
  for i in $(seq 1 20); do
    if ! is_pid_running "$pid"; then
      rm -f "$pf"
      echo "Остановлен (порт $port)."
      return 0
    fi
    sleep 0.5
  done

  echo "PID $pid не завершился за 10s, отправляю SIGKILL..."
  kill -KILL "$pid" 2>/dev/null || true
  rm -f "$pf"
  echo "Остановлен принудительно (порт $port)."
}

cmd_restart() {
  local target="${1:-}"
  local port="${2:-8080}"
  local arg="${3:-}"

  # Позволяет `./configs/llm-ctl.sh restart` без аргументов или `restart 8080`
  if [[ "$target" =~ ^[0-9]+$ ]]; then
    port="$target"
    target=""
  fi

  local mf
  mf="$(meta_file "$port")"
  if [ -z "$target" ] && [ -f "$mf" ]; then
    # shellcheck disable=SC1090
    source "$mf"
    target="${TARGET:-}"
    arg="${arg:-${ARG:-}}"
  fi

  if [ -z "$target" ]; then
    echo "Ошибка: не найден сохранённый target для порта $port. Укажи явно: $0 restart qwen4 $port" >&2
    exit 1
  fi

  cmd_stop "$port"
  cmd_start "$target" "$port" "$arg"
}

cmd_log() {
  local port="${1:-8080}"
  local lines="${2:-50}"
  local lf
  lf="$(log_file "$port")"
  if [ ! -f "$lf" ]; then
    echo "Лог-файл ещё не создан: $lf" >&2
    exit 1
  fi
  exec tail -n "$lines" -f "$lf"
}

cmd_status() {
  local port="${1:-8080}"
  local pid mf target arg lf
  pid="$(read_pid "$port")"
  mf="$(meta_file "$port")"
  lf="$(log_file "$port")"
  target="unknown"
  arg=""
  if [ -f "$mf" ]; then
    # shellcheck disable=SC1090
    source "$mf"
    target="${TARGET:-unknown}"
    arg="${ARG:-}"
  fi

  if is_pid_running "$pid"; then
    echo "RUNNING: target=$target port=$port arg=${arg:-default} pid=$pid"
    if curl -fsS "http://127.0.0.1:$port/health" >/dev/null 2>&1; then
      echo "HEALTH:  ok (http://127.0.0.1:$port/health)"
    elif curl -fsS "http://127.0.0.1:$port/v1/models" >/dev/null 2>&1; then
      echo "HEALTH:  ok (http://127.0.0.1:$port/v1/models)"
    else
      echo "HEALTH:  not ready yet"
    fi
  else
    echo "STOPPED: port=$port (last target=$target)"
  fi
  echo "LOG:     $lf"
  echo "SWAP:    $(sysctl -n vm.swapusage 2>/dev/null || echo 'n/a')"
}

ACTION="${1:-help}"
shift || true

case "$ACTION" in
  start)   cmd_start "$@" ;;
  stop)    cmd_stop "$@" ;;
  restart) cmd_restart "$@" ;;
  log|logs) cmd_log "$@" ;;
  status)  cmd_status "$@" ;;
  -h|--help|help) usage ;;
  *)
    echo "Неизвестная команда: $ACTION" >&2
    usage >&2
    exit 1
    ;;
esac
