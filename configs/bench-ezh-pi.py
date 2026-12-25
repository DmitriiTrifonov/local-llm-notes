#!/usr/bin/env python3
"""Launch `ezh` with a transparent `pi` RPC trace shim and save benchmark artifacts.

Prepends a temporary `bin/pi` wrapper to PATH before launching `ezh`, records all
`ezh <-> pi` stdin/stdout/stderr traffic with timestamps into
`benchmarks/artifacts/YYYY-MM-DD-ezh-pi-<topic>/`, and generates `summary.json`,
`summary.md`, and `reproduce.md` when `ezh` exits.

Strictly offline / loopback-only (`127.0.0.1`, `localhost`, `::1`).
Stdlib-only. Writes only `.jsonl`, `.txt`, `.json`, `.md` (never `.log`).
"""

from __future__ import annotations

import argparse
import datetime as dt
import ipaddress
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parent.parent


def ensure_loopback(base_url: str) -> str:
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme in {base_url!r}")
    host = parsed.hostname or ""
    if host.lower() == "localhost":
        return base_url.rstrip("/")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError as exc:
        raise ValueError(f"Refusing non-loopback host {host!r} in {base_url!r}") from exc
    if not ip.is_loopback:
        raise ValueError(f"Refusing non-loopback IP {host!r} in {base_url!r}")
    return base_url.rstrip("/")


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip().lower()).strip("-._")
    return slug or "session"


def fetch_json(url: str, timeout: float = 3.0) -> dict[str, Any] | None:
    try:
        req = urllib.request.Request(url, headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except Exception:
        return None


def probe_server(base_url: str) -> dict[str, Any]:
    info: dict[str, Any] = {"base_url": base_url, "reachable": False}
    parsed = urllib.parse.urlparse(base_url)
    root_url = f"{parsed.scheme}://{parsed.netloc}"
    models_data = fetch_json(f"{base_url}/models")
    if models_data and models_data.get("data"):
        info["reachable"] = True
        info["model_id"] = str(models_data["data"][0].get("id") or "")
    props_data = fetch_json(f"{root_url}/props")
    if props_data:
        info["reachable"] = True
        dgs = props_data.get("default_generation_settings") or {}
        if "n_ctx" in dgs:
            info["n_ctx"] = dgs["n_ctx"]
        if props_data.get("model_path"):
            info["model_path"] = str(props_data["model_path"])
    return info


def get_swap_used_mb() -> float | None:
    try:
        out = subprocess.check_output(
            ["sysctl", "-n", "vm.swapusage"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return None
    m = re.search(r"used\s*=\s*([0-9.]+)M", out)
    return float(m.group(1)) if m else None


def capture_lsof(port: int, out_path: Path) -> None:
    try:
        proc = subprocess.run(
            ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-a"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        content = (proc.stdout or "") + (proc.stderr or "")
    except Exception as exc:
        content = f"lsof failed: {exc}\n"
    out_path.write_text(content or "(no listeners on port)\n", encoding="utf-8")


def capture_git_info(target: Path) -> dict[str, str]:
    info: dict[str, str] = {}
    for key, cmd in (
        ("branch", ["git", "rev-parse", "--abbrev-ref", "HEAD"]),
        ("commit", ["git", "rev-parse", "--short", "HEAD"]),
    ):
        try:
            proc = subprocess.run(
                cmd, cwd=target, capture_output=True, text=True, timeout=5
            )
            if proc.returncode == 0:
                info[key] = proc.stdout.strip()
        except Exception:
            pass
    return info


def capture_git_diff_stat(target: Path, start_commit: str | None, out_path: Path) -> str | None:
    sections: list[str] = []
    end_commit: str | None = None
    try:
        head_proc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=target,
            capture_output=True,
            text=True,
            timeout=5,
        )
        if head_proc.returncode != 0:
            out_path.write_text("(not a git repository)\n", encoding="utf-8")
            return None
        end_commit = head_proc.stdout.strip()
    except Exception as exc:
        out_path.write_text(f"git rev-parse failed: {exc}\n", encoding="utf-8")
        return None

    if start_commit and end_commit and start_commit != end_commit:
        try:
            proc = subprocess.run(
                ["git", "diff", "--stat", f"{start_commit}..{end_commit}"],
                cwd=target,
                capture_output=True,
                text=True,
                timeout=10,
            )
            sections.append(
                f"=== committed ({start_commit}..{end_commit}) ===\n"
                + (proc.stdout or "(no diff)\n")
            )
        except Exception as exc:
            sections.append(f"=== committed ({start_commit}..{end_commit}) ===\nerror: {exc}\n")

    try:
        proc = subprocess.run(
            ["git", "diff", "--stat"],
            cwd=target,
            capture_output=True,
            text=True,
            timeout=10,
        )
        sections.append("=== unstaged ===\n" + (proc.stdout or "(no unstaged diff)\n"))
    except Exception as exc:
        sections.append(f"=== unstaged ===\nerror: {exc}\n")

    out_path.write_text("\n".join(sections), encoding="utf-8")
    return end_commit


SHIM_TEMPLATE = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import datetime as dt
    import json
    import os
    import subprocess
    import sys
    import threading
    import time

    REAL_PI = os.environ["EZH_BENCH_REAL_PI"]
    OUT_DIR = os.environ["EZH_BENCH_OUT_DIR"]
    RUN_ID = f"{time.time_ns()}"
    T0 = time.monotonic()

    os.makedirs(OUT_DIR, exist_ok=True)
    lock = threading.Lock()

    def now_iso():
        return dt.datetime.now().astimezone().isoformat(timespec="milliseconds")

    def append_jsonl(filename, obj):
        path = os.path.join(OUT_DIR, filename)
        line = json.dumps(obj, ensure_ascii=False) + "\\n"
        with lock:
            with open(path, "a", encoding="utf-8") as fh:
                fh.write(line)
                fh.flush()

    def decode_line(raw_bytes):
        text = raw_bytes.decode("utf-8", errors="replace").rstrip("\\r\\n")
        stripped = text.strip()
        if stripped.startswith("{") or stripped.startswith("["):
            try:
                return json.loads(stripped)
            except Exception:
                pass
        return text

    def pump_in(src, dst):
        try:
            while True:
                chunk = src.readline()
                if not chunk:
                    break
                append_jsonl(
                    "rpc-in.jsonl",
                    {
                        "ts": now_iso(),
                        "rel_s": round(time.monotonic() - T0, 4),
                        "run_id": RUN_ID,
                        "data": decode_line(chunk),
                    },
                )
                dst.write(chunk)
                dst.flush()
        except BrokenPipeError:
            pass
        finally:
            try:
                dst.close()
            except Exception:
                pass

    def pump_out(src, dst, jsonl_name):
        try:
            while True:
                chunk = src.readline()
                if not chunk:
                    break
                append_jsonl(
                    jsonl_name,
                    {
                        "ts": now_iso(),
                        "rel_s": round(time.monotonic() - T0, 4),
                        "run_id": RUN_ID,
                        "data": decode_line(chunk),
                    },
                )
                dst.write(chunk)
                dst.flush()
        except BrokenPipeError:
            pass

    def pump_err(src, dst):
        err_path = os.path.join(OUT_DIR, "rpc-stderr.txt")
        try:
            while True:
                chunk = src.readline()
                if not chunk:
                    break
                with lock:
                    with open(err_path, "ab") as fh:
                        fh.write(chunk)
                dst.write(chunk)
                dst.flush()
        except BrokenPipeError:
            pass

    def is_rpc_mode(argv):
        for i, arg in enumerate(argv):
            if arg == "--mode=rpc":
                return True
            if arg == "--mode" and i + 1 < len(argv) and argv[i + 1] == "rpc":
                return True
        return False

    started_at = now_iso()
    args = sys.argv[1:]
    if not is_rpc_mode(args):
        os.execv(REAL_PI, [REAL_PI, *args])

    append_jsonl(
        "rpc-meta.jsonl",
        {
            "event": "start",
            "run_id": RUN_ID,
            "ts": started_at,
            "cwd": os.getcwd(),
            "argv": [REAL_PI, *args],
        },
    )

    proc = subprocess.Popen(
        [REAL_PI, *args],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        bufsize=0,
    )

    t_in = threading.Thread(target=pump_in, args=(sys.stdin.buffer, proc.stdin), daemon=True)
    t_out = threading.Thread(
        target=pump_out, args=(proc.stdout, sys.stdout.buffer, "rpc-out.jsonl"), daemon=True
    )
    t_err = threading.Thread(target=pump_err, args=(proc.stderr, sys.stderr.buffer), daemon=True)
    t_in.start()
    t_out.start()
    t_err.start()

    rc = proc.wait()
    t_out.join(timeout=2.0)
    t_err.join(timeout=2.0)

    append_jsonl(
        "rpc-meta.jsonl",
        {
            "event": "end",
            "run_id": RUN_ID,
            "ts": now_iso(),
            "duration_s": round(time.monotonic() - T0, 4),
            "exit_code": rc,
        },
    )
    sys.exit(rc)
    """
)


def parse_rpc_artifacts(out_dir: Path) -> dict[str, Any]:
    turns = 0
    tool_calls = 0
    tool_errors = 0
    tokens_in = 0
    tokens_out = 0
    tokens_cached = 0
    agent_ends = 0
    out_events = 0
    in_events = 0
    runs: dict[str, dict[str, Any]] = {}

    meta_path = out_dir / "rpc-meta.jsonl"
    if meta_path.exists():
        for line in meta_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            rid = str(rec.get("run_id") or "")
            if not rid:
                continue
            entry = runs.setdefault(rid, {})
            if rec.get("event") == "start":
                entry["argv"] = rec.get("argv")
                entry["cwd"] = rec.get("cwd")
            elif rec.get("event") == "end":
                entry["duration_s"] = rec.get("duration_s", 0.0)
                entry["exit_code"] = rec.get("exit_code")

    in_path = out_dir / "rpc-in.jsonl"
    if in_path.exists():
        in_events = sum(
            1 for line in in_path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()
        )

    out_path = out_dir / "rpc-out.jsonl"
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            out_events += 1
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            evt = rec.get("data")
            if not isinstance(evt, dict):
                continue
            etype = evt.get("type")
            if etype == "turn_end":
                turns += 1
                msg = evt.get("message") or {}
                usage = msg.get("usage") or {}
                tokens_in += int(usage.get("input", 0) or 0)
                tokens_out += int(usage.get("output", 0) or 0)
                tokens_cached += int(usage.get("cacheRead", 0) or 0)
            elif etype == "tool_execution_start":
                tool_calls += 1
            elif etype == "tool_execution_end" and evt.get("isError"):
                tool_errors += 1
            elif etype == "agent_end":
                agent_ends += 1

    total_prompt = tokens_in + tokens_cached
    cache_hit_pct = round((tokens_cached / total_prompt) * 100.0, 1) if total_prompt > 0 else 0.0
    rpc_wall_s = round(sum(float(r.get("duration_s", 0.0) or 0.0) for r in runs.values()), 2)

    return {
        "pi_invocations": len(runs),
        "rpc_in_events": in_events,
        "rpc_out_events": out_events,
        "rpc_wall_s": rpc_wall_s,
        "agent_ends": agent_ends,
        "turns": turns,
        "tool_calls": tool_calls,
        "tool_errors": tool_errors,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tokens_cached": tokens_cached,
        "cache_hit_pct": cache_hit_pct,
    }


def portable_path(path: Path) -> str:
    home = str(Path.home())
    text = str(path)
    if text.startswith(home):
        return "$HOME" + text[len(home) :]
    return text


def write_reproduce_md(
    out_dir: Path,
    topic: str,
    target: Path,
    base_url: str,
    server_info: dict[str, Any],
    git_info: dict[str, str],
    ezh_cmd: list[str],
) -> None:
    lines = [
        f"# Reproduce: ezh + pi RPC (`{topic}`)",
        "",
        f"- **Дата:** {dt.date.today().isoformat()}",
        f"- **Целевой каталог:** `{portable_path(target)}`",
        f"- **Git:** `{git_info.get('branch', 'n/a')}` @ `{git_info.get('commit', 'n/a')}`",
        f"- **Локальный API:** `{base_url}`",
        f"- **Модель:** `{server_info.get('model_id', 'unknown')}`",
        f"- **n_ctx (из `/props`):** `{server_info.get('n_ctx', 'n/a')}`",
        "",
        "## Запуск",
        "",
        "```bash",
        f"# 1. Убедиться, что локальный сервер слушает {base_url}",
        f"curl -s {base_url}/models",
        "",
        "# 2. Запустить ezh с прозрачным RPC-логгером pi",
        f"python3 configs/bench-ezh-pi.py --topic {topic} --target \"{portable_path(target)}\" --base-url {base_url}",
        "```",
        "",
        "Фактическая команда `ezh`:",
        "",
        "```text",
        " ".join(ezh_cmd),
        "```",
        "",
        "## Проверки",
        "",
        "```bash",
        "sysctl vm.swapusage",
        "lsof -nP -iTCP -sTCP:LISTEN -a",
        "```",
        "",
        "## Артефакты в этой папке",
        "",
        "- `rpc-meta.jsonl` — старт/завершение каждого вызова `pi`, `cwd`, `argv`, длительность, код выхода.",
        "- `rpc-in.jsonl` — весь поток `ezh -> pi` с таймстемпами (`ts`, `rel_s`).",
        "- `rpc-out.jsonl` — весь поток `pi -> ezh` с таймстемпами (`ts`, `rel_s`).",
        "- `rpc-stderr.txt` — stderr процессов `pi` (если был).",
        "- `server-lsof.txt` — снимок listening-сокета локального сервера.",
        "- `git-diff-stat.txt` — `git diff --stat` после выхода из `ezh`.",
        "- `summary.json` / `summary.md` — агрегированные метрики сессии.",
        "",
    ]
    (out_dir / "reproduce.md").write_text("\n".join(lines), encoding="utf-8")


def write_summary_md(out_dir: Path, summary: dict[str, Any]) -> None:
    lines = [
        f"# Сводка прогона: `{summary['topic']}`",
        "",
        f"- **Дата:** {summary['date']}",
        f"- **Wall-clock (`ezh`):** `{summary['ezh_wall_s']}s` (exit `{summary['ezh_exit_code']}`)",
        f"- **Суммарное время `pi`:** `{summary['rpc_wall_s']}s` (вызовов: `{summary['pi_invocations']}`)",
        f"- **Локальный API:** `{summary['base_url']}`",
        f"- **Модель:** `{summary.get('model_id') or 'unknown'}` (`n_ctx`: `{summary.get('n_ctx', 'n/a')}`)",
        f"- **Ходы / tool calls / tool errors:** `{summary['turns']}` / `{summary['tool_calls']}` / `{summary['tool_errors']}`",
        f"- **Токены (`in` / `out` / `cached`):** `{summary['tokens_in']}` / `{summary['tokens_out']}` / `{summary['tokens_cached']}` (cache hit: **`{summary['cache_hit_pct']}%`**)",
        f"- **RPC-событий (`in` / `out` / `agent_end`):** `{summary['rpc_in_events']}` / `{summary['rpc_out_events']}` / `{summary['agent_ends']}`",
        f"- **Swap (`before` → `after` / `delta`):** `{summary['swap_before_mb']} MB` → `{summary['swap_after_mb']} MB` (`{summary['swap_delta_mb']} MB`)",
        "",
        "## Файлы",
        "",
        "- [reproduce.md](./reproduce.md)",
        "- [summary.json](./summary.json)",
        "- [rpc-meta.jsonl](./rpc-meta.jsonl)",
        "- [rpc-in.jsonl](./rpc-in.jsonl)",
        "- [rpc-out.jsonl](./rpc-out.jsonl)",
        "- [server-lsof.txt](./server-lsof.txt)",
        "- [git-diff-stat.txt](./git-diff-stat.txt)",
        "",
    ]
    (out_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Launch ezh with a transparent offline pi RPC trace shim and save artifacts."
    )
    ap.add_argument("--topic", default="session", help="Short artifact topic slug (default: session)")
    ap.add_argument(
        "--target",
        default=os.getcwd(),
        help="Project directory to open in ezh (default: current working directory)",
    )
    ap.add_argument(
        "--base-url",
        default="http://127.0.0.1:8080/v1",
        help="Loopback OpenAI-compatible server URL (default: http://127.0.0.1:8080/v1)",
    )
    ap.add_argument(
        "--out-dir",
        default="",
        help="Explicit artifact output directory (default: benchmarks/artifacts/YYYY-MM-DD-ezh-pi-<topic>)",
    )
    ap.add_argument("--ezh-bin", default="", help="Path to ezh binary (default: auto from PATH)")
    ap.add_argument("--pi-bin", default="", help="Path to real pi binary (default: auto from PATH)")
    ap.add_argument(
        "ezh_args",
        nargs=argparse.REMAINDER,
        help="Extra arguments forwarded to ezh (prefix with --)",
    )
    args = ap.parse_args()

    base_url = ensure_loopback(args.base_url)
    parsed_url = urllib.parse.urlparse(base_url)
    port = parsed_url.port or (443 if parsed_url.scheme == "https" else 80)

    target = Path(args.target).expanduser().resolve()
    if not target.exists():
        print(f"Ошибка: целевой каталог не найден: {target}", file=sys.stderr)
        return 1

    ezh_bin = args.ezh_bin or shutil.which("ezh")
    if not ezh_bin:
        print("Ошибка: не найден бинарник `ezh` в PATH (укажи --ezh-bin).", file=sys.stderr)
        return 1

    pi_bin = args.pi_bin or shutil.which("pi")
    if not pi_bin:
        print(
            "Ошибка: не найден бинарник `pi` в PATH (укажи --pi-bin /path/to/pi).",
            file=sys.stderr,
        )
        return 1

    topic = slugify(args.topic)
    today = dt.date.today().isoformat()
    if args.out_dir:
        out_dir = Path(args.out_dir).expanduser().resolve()
    else:
        base_out = REPO_ROOT / "benchmarks" / "artifacts" / f"{today}-ezh-pi-{topic}"
        out_dir = base_out
        if out_dir.exists() and any(out_dir.iterdir()):
            stamp = dt.datetime.now().strftime("%H%M%S")
            out_dir = REPO_ROOT / "benchmarks" / "artifacts" / f"{today}-ezh-pi-{topic}-{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)

    extra_args = list(args.ezh_args)
    if extra_args and extra_args[0] == "--":
        extra_args = extra_args[1:]
    ezh_cmd = [ezh_bin, *extra_args]

    server_info = probe_server(base_url)
    git_info = capture_git_info(target)
    swap_before = get_swap_used_mb()
    capture_lsof(port, out_dir / "server-lsof.txt")
    write_reproduce_md(out_dir, topic, target, base_url, server_info, git_info, ezh_cmd)

    print(f"[bench-ezh-pi] Артефакты: {out_dir}")
    print(f"[bench-ezh-pi] Сервер: {base_url} | model={server_info.get('model_id', 'n/a')} | n_ctx={server_info.get('n_ctx', 'n/a')}")
    print(f"[bench-ezh-pi] Real pi: {pi_bin}")
    print("[bench-ezh-pi] Примечание: если сессия ezh для этого проекта уже запущена, сначала закрой её (ezh kill), чтобы подхватился PATH-шим.")

    with tempfile.TemporaryDirectory(prefix="ezh-pi-shim-") as tmp_dir:
        shim_dir = Path(tmp_dir)
        shim_path = shim_dir / "pi"
        shim_path.write_text(SHIM_TEMPLATE, encoding="utf-8")
        shim_path.chmod(0o755)

        env = os.environ.copy()
        env.update(
            {
                "PATH": f"{shim_dir}{os.pathsep}{env.get('PATH', '')}",
                "EZH_BENCH_REAL_PI": pi_bin,
                "EZH_BENCH_OUT_DIR": str(out_dir),
                "PI_OFFLINE": "1",
                "PI_TELEMETRY": "0",
                "HF_HUB_OFFLINE": "1",
                "HF_HUB_DISABLE_TELEMETRY": "1",
                "OPENAI_API_KEY": "local-offline",
            }
        )

        t_start = time.monotonic()
        rc = subprocess.call(ezh_cmd, cwd=target, env=env)
        wall_s = round(time.monotonic() - t_start, 2)

    swap_after = get_swap_used_mb()
    swap_delta = (
        round(swap_after - swap_before, 2)
        if swap_before is not None and swap_after is not None
        else None
    )
    end_commit = capture_git_diff_stat(target, git_info.get("commit"), out_dir / "git-diff-stat.txt")

    rpc_stats = parse_rpc_artifacts(out_dir)
    summary = {
        "date": today,
        "topic": topic,
        "target": portable_path(target),
        "git_branch": git_info.get("branch"),
        "git_commit": git_info.get("commit"),
        "git_commit_after": end_commit,
        "base_url": base_url,
        "model_id": server_info.get("model_id"),
        "n_ctx": server_info.get("n_ctx"),
        "ezh_wall_s": wall_s,
        "ezh_exit_code": rc,
        "swap_before_mb": swap_before,
        "swap_after_mb": swap_after,
        "swap_delta_mb": swap_delta,
        **rpc_stats,
    }
    (out_dir / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    write_summary_md(out_dir, summary)

    print()
    print(f"[bench-ezh-pi] Готово! Артефакты сохранены в: {out_dir}")
    print(
        f"[bench-ezh-pi] wall={wall_s}s | pi_calls={summary['pi_invocations']} | "
        f"turns={summary['turns']} | tools={summary['tool_calls']} (err={summary['tool_errors']}) | "
        f"tok={summary['tokens_in']}/{summary['tokens_out']} (cache {summary['cache_hit_pct']}%)"
    )
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
