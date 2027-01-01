#!/usr/bin/env python3
"""Automated offline research grid runner for `ezh` ACP/RPC agents.

Drives a matrix of (config x task) using the installed `ezh` CLI:
  1. Optionally starts/restarts local loopback servers via `configs/llm-ctl.sh`
     (grouped by server_target so heavy models reload only once per batch).
  2. Starts a headless `ezh` session for the target repo.
  3. For each (config, task), spawns `ezh agent rpc|acp --no-attach --worktree
     exp/<topic>/<config>__<task> --permissions <mode> -- <command...>`.
  4. Runs optional setup slash commands (e.g. `/model ...`, `/effort ...`).
  5. Dispatches the task prompt via `ezh agent send`, waits via `ezh agent wait`,
     and reads structured telemetry via `ezh agent status --json`.
  6. Runs optional `verify_cmd` inside the created git worktree and captures
     `git diff --stat`, `vm.swapusage` delta, and `lsof -a`.
  7. Writes `summary.json`, `summary.md`, and `reproduce.md` into
     `benchmarks/artifacts/YYYY-MM-DD-<topic>/` (no `.log` files).

Stdlib-only. Strictly offline / loopback-only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parent.parent
LLM_CTL = REPO_ROOT / "configs" / "llm-ctl.sh"


def expand_path(raw: str) -> Path:
    return Path(os.path.expandvars(raw)).expanduser().resolve()


def portable_path(path: Path) -> str:
    home = str(Path.home())
    text = str(path)
    if text.startswith(home):
        return "$HOME" + text[len(home) :]
    return text


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", text.strip().lower()).strip("-._")
    return slug or "run"


def get_swap_used_mb() -> float | None:
    try:
        out = subprocess.check_output(
            ["sysctl", "-n", "vm.swapusage"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return None
    m = re.search(r"used\s*=\s*([0-9.]+)M", out)
    return float(m.group(1)) if m else None


def capture_lsof(port: int) -> str:
    try:
        proc = subprocess.run(
            ["lsof", "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-a"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        return ((proc.stdout or "") + (proc.stderr or "")).strip() or "(no listeners)"
    except Exception as exc:
        return f"lsof failed: {exc}"


def probe_local_model(port: int) -> tuple[str, int]:
    """Query loopback /v1/models and optional /props for model id and n_ctx."""
    model_id = "local"
    n_ctx = 65536
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/v1/models", timeout=3
        ) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        models = data.get("data") or []
        if models and models[0].get("id"):
            model_id = str(models[0]["id"])
    except Exception:
        pass
    try:
        with urllib.request.urlopen(
            f"http://127.0.0.1:{port}/props", timeout=3
        ) as resp:
            props = json.loads(resp.read().decode("utf-8"))
        dgs = props.get("default_generation_settings") or {}
        if isinstance(dgs.get("n_ctx"), int) and dgs["n_ctx"] > 0:
            n_ctx = int(dgs["n_ctx"])
    except Exception:
        pass
    return model_id, n_ctx


def write_isolated_opencode_config(
    cell_dir: Path, port: int, model_id: str, n_ctx: int
) -> Path:
    """Create a strictly loopback opencode.json inside cell_dir."""
    opencode_cfg = {
        "$schema": "https://opencode.ai/config.json",
        "model": f"local/{model_id}",
        "small_model": f"local/{model_id}",
        "provider": {
            "local": {
                "npm": "@ai-sdk/openai-compatible",
                "name": "Local Offline",
                "options": {
                    "baseURL": f"http://127.0.0.1:{port}/v1",
                    "apiKey": "local-offline",
                },
                "models": {
                    model_id: {
                        "name": model_id,
                        "limit": {
                            "context": n_ctx,
                            "output": min(8192, n_ctx),
                        },
                    }
                },
            }
        },
        "permission": {
            "edit": "allow",
            "bash": "allow",
            "webfetch": "deny",
        },
    }
    cfg_path = cell_dir / "opencode-local.json"
    cfg_path.write_text(json.dumps(opencode_cfg, indent=2) + "\n", encoding="utf-8")
    return cfg_path


def offline_env() -> dict[str, str]:
    env = os.environ.copy()
    home = str(Path.home())
    extra_path = f"{home}/.local/bin:{home}/go/bin"
    env["PATH"] = f"{extra_path}{os.pathsep}{env.get('PATH', '')}"
    env.update(
        {
            "HF_HUB_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "PI_OFFLINE": "1",
            "PI_TELEMETRY": "0",
            "OPENAI_API_KEY": "local-offline",
        }
    )
    return env


def run_cmd(
    cmd: list[str],
    *,
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
    timeout: int | None = None,
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=cwd,
        env=env,
        text=True,
        capture_output=True,
        timeout=timeout,
    )


def parse_started_agent_id(stdout: str) -> str:
    m = re.search(r"^started\s+(\S+)\s+\(pid\s+\d+\)", stdout, re.MULTILINE)
    if not m:
        raise RuntimeError(f"Could not parse agent ID from output:\n{stdout}")
    return m.group(1)


def capture_git_diff_stat(worktree: Path, base_ref: str) -> tuple[str, bool]:
    try:
        proc = run_cmd(["git", "diff", "--stat", base_ref], cwd=worktree, timeout=15)
        untracked = run_cmd(
            ["git", "status", "--porcelain"], cwd=worktree, timeout=15
        )
        ahead = run_cmd(
            ["git", "rev-list", "--count", f"{base_ref}..HEAD"], cwd=worktree, timeout=15
        )
        diff_out = proc.stdout.strip()
        status_lines = [
            ln for ln in untracked.stdout.splitlines() if ln.strip() and not ln.strip().endswith(".plan.md")
        ]
        status_out = "\n".join(status_lines)
        ahead_n = 0
        if ahead.returncode == 0 and ahead.stdout.strip().isdigit():
            ahead_n = int(ahead.stdout.strip())
        has_diff = bool(diff_out or status_out or ahead_n > 0)
        text = (
            f"=== commits ahead of {base_ref}: {ahead_n} ===\n\n"
            f"=== git diff --stat {base_ref} ===\n"
            f"{diff_out or '(no tracked diff)'}\n\n"
            f"=== git status --porcelain ===\n"
            f"{status_out or '(clean)'}\n"
        )
        return text, has_diff
    except Exception as exc:
        return f"git diff failed: {exc}\n", False


def compute_verdict(record: dict[str, Any], has_verify_cmd: bool) -> str:
    if record.get("last_error"):
        return "ERROR"
    if has_verify_cmd and not record.get("has_diff", False):
        return "NO_DIFF"
    v_exit = record.get("verify_exit")
    if v_exit is None:
        return "n/a"
    return "PASS" if v_exit == 0 else f"FAIL({v_exit})"


def format_duration_flag(seconds: int) -> str:
    return f"{max(1, int(seconds))}s"


def resolve_prompt(task: dict[str, Any], manifest_dir: Path) -> str:
    if task.get("prompt_file"):
        p = Path(os.path.expandvars(str(task["prompt_file"]))).expanduser()
        if not p.is_absolute():
            p = (manifest_dir / p).resolve()
        return p.read_text(encoding="utf-8")
    return str(task.get("prompt") or "")


def write_reproduce_md(
    out_dir: Path,
    manifest_path: Path,
    topic: str,
    repo: Path,
    port: int,
    manage_server: bool,
) -> None:
    lines = [
        f"# Reproduce: ezh RPC/ACP matrix (`{topic}`)",
        "",
        f"- **Дата:** {dt.date.today().isoformat()}",
        f"- **Манифест:** `{portable_path(manifest_path)}`",
        f"- **Репозиторий:** `{portable_path(repo)}`",
        f"- **Порт:** `127.0.0.1:{port}` (`manage_server={manage_server}`)",
        "",
        "## Запуск",
        "",
        "```bash",
        f"python3 configs/run-ezh-matrix.py --manifest \"{portable_path(manifest_path)}\"",
        "```",
        "",
        "## Проверка окружения и веток",
        "",
        "```bash",
        "sysctl vm.swapusage",
        f"lsof -nP -iTCP:{port} -sTCP:LISTEN -a",
        "ezh ls",
        "```",
        "",
    ]
    (out_dir / "reproduce.md").write_text("\n".join(lines), encoding="utf-8")


def parse_transcript_metrics(text: str) -> dict[str, int]:
    """Extract ground-truth compaction and tool counters from ezh transcript.txt."""
    compactions = 0
    tool_calls = 0
    tool_errors = 0
    for line in text.splitlines():
        if line.startswith("compact: done"):
            compactions += 1
        elif line.startswith("tool: ") and line.endswith(" [running]"):
            tool_calls += 1
        elif re.match(r"^tool:\s+\S+\s+failed(?:\s|$)", line):
            tool_errors += 1
    return {
        "compactions_transcript": compactions,
        "tool_calls_transcript": tool_calls,
        "tool_errors_transcript": tool_errors,
    }


def write_summary_md(out_dir: Path, topic: str, results: list[dict[str, Any]]) -> None:
    lines = [
        f"# Сводка матрицы `ezh` RPC/ACP: `{topic}`",
        "",
        "| Config | Kind | Task | State | Verify | Wall (s) | Turns | Compact | In | Out | Cached | Swap Δ (MB) | Branch |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for r in results:
        verdict = r.get("verdict") or "n/a"
        swap_d = r.get("swap_delta_mb")
        swap_str = f"{swap_d:+.1f}" if isinstance(swap_d, (int, float)) else "n/a"
        lines.append(
            f"| `{r['config_id']}` | `{r['kind']}` | `{r['task_id']}` | "
            f"`{r.get('state', 'error')}` | **{verdict}** | {r.get('wall_s', 0):.1f} | "
            f"{r.get('turns', 0)} | {r.get('compactions', 0)} | {r.get('input_tokens', 0)} | "
            f"{r.get('output_tokens', 0)} | {r.get('cached_read', 0)} | {swap_str} | `{r.get('branch', '')}` |"
        )
    lines.append("")
    lines.append("## Ревью веток")
    lines.append("")
    lines.append("```bash")
    for r in results:
        if r.get("branch"):
            lines.append(f"git diff main...{r['branch']}   # {r['config_id']} / {r['task_id']}")
    lines.append("```")
    lines.append("")
    (out_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def run_single_cell(
    *,
    ezh_bin: str,
    session_name: str,
    repo: Path,
    base_commit: str,
    topic: str,
    port: int,
    default_timeout_s: int,
    keep_agents: bool,
    cfg: dict[str, Any],
    task: dict[str, Any],
    manifest_dir: Path,
    out_dir: Path,
    env: dict[str, str],
) -> dict[str, Any]:
    config_id = str(cfg["id"])
    task_id = str(task["id"])
    kind = str(cfg["kind"]).lower()
    if kind not in ("acp", "rpc"):
        raise ValueError(f"Unsupported agent kind {kind!r} in config {config_id!r}")
    branch = f"exp/{slugify(topic)}/{slugify(config_id)}__{slugify(task_id)}"
    cell_dir = out_dir / f"{slugify(config_id)}__{slugify(task_id)}"
    cell_dir.mkdir(parents=True, exist_ok=True)

    prompt_text = resolve_prompt(task, manifest_dir)
    if not prompt_text.strip():
        raise ValueError(f"Empty prompt for task {task_id!r}")
    prompt_path = cell_dir / "prompt.txt"
    prompt_path.write_text(prompt_text, encoding="utf-8")

    timeout_s = int(task.get("timeout_s") or cfg.get("timeout_s") or default_timeout_s)
    permissions = str(cfg.get("permissions") or "auto")
    command = [str(x) for x in cfg["command"]]

    # Auto-isolate opencode ACP runs onto loopback so global configs (e.g. cloud
    # defaults) are never touched and never called.
    isolate_oc = cfg.get("isolate_opencode")
    if isolate_oc is None:
        isolate_oc = kind == "acp" and Path(command[0]).name == "opencode"
    if isolate_oc:
        model_id, n_ctx = probe_local_model(port)
        oc_cfg_path = write_isolated_opencode_config(cell_dir, port, model_id, n_ctx)
        command = [
            "env",
            f"OPENCODE_CONFIG={oc_cfg_path}",
            "OPENCODE_DISABLE_AUTOUPDATE=1",
            "OPENCODE_DISABLE_LSP_DOWNLOAD=1",
            "HF_HUB_OFFLINE=1",
            "HF_HUB_DISABLE_TELEMETRY=1",
            "OPENAI_API_KEY=local-offline",
            *command,
        ]

    swap_before = get_swap_used_mb()
    (cell_dir / "server-lsof.txt").write_text(capture_lsof(port) + "\n", encoding="utf-8")

    record: dict[str, Any] = {
        "config_id": config_id,
        "task_id": task_id,
        "kind": kind,
        "branch": branch,
        "permissions": permissions,
        "server_target": cfg.get("server_target"),
        "swap_before_mb": swap_before,
        "state": "error",
        "verify_exit": None,
        "has_diff": False,
        "verdict": "ERROR",
    }

    t0 = time.monotonic()
    agent_id = ""
    try:
        start_cmd = [
            ezh_bin,
            "agent",
            kind,
            "--session",
            session_name,
            "--no-attach",
            "--worktree",
            branch,
            "--permissions",
            permissions,
            "--",
            *command,
        ]
        started = run_cmd(start_cmd, cwd=repo, env=env, timeout=30)
        (cell_dir / "start.txt").write_text(
            f"CMD: {' '.join(start_cmd)}\nRC: {started.returncode}\n"
            f"STDOUT:\n{started.stdout}\nSTDERR:\n{started.stderr}\n",
            encoding="utf-8",
        )
        if started.returncode != 0:
            raise RuntimeError(f"ezh agent {kind} failed: {started.stderr.strip()}")
        agent_id = parse_started_agent_id(started.stdout)
        record["agent_id"] = agent_id

        for setup_cmd in cfg.get("setup_commands") or []:
            s_res = run_cmd(
                [ezh_bin, "agent", "send", "--session", session_name, agent_id, str(setup_cmd)],
                cwd=repo,
                env=env,
                timeout=30,
            )
            if s_res.returncode != 0:
                raise RuntimeError(f"setup command {setup_cmd!r} failed: {s_res.stderr.strip()}")
            w_res = run_cmd(
                [
                    ezh_bin,
                    "agent",
                    "wait",
                    "--session",
                    session_name,
                    "--timeout",
                    "60s",
                    "--json",
                    agent_id,
                ],
                cwd=repo,
                env=env,
                timeout=75,
            )
            if w_res.returncode != 0:
                raise RuntimeError(f"setup wait failed: {w_res.stderr.strip()}")

        send_res = run_cmd(
            [
                ezh_bin,
                "agent",
                "send",
                "--session",
                session_name,
                "--file",
                str(prompt_path),
                "--json",
                agent_id,
            ],
            cwd=repo,
            env=env,
            timeout=30,
        )
        if send_res.returncode != 0:
            raise RuntimeError(f"ezh agent send failed: {send_res.stderr.strip()}")

        wait_res = run_cmd(
            [
                ezh_bin,
                "agent",
                "wait",
                "--session",
                session_name,
                "--timeout",
                format_duration_flag(timeout_s),
                "--json",
                agent_id,
            ],
            cwd=repo,
            env=env,
            timeout=timeout_s + 30,
        )
        record["wait_exit"] = wait_res.returncode
        status: dict[str, Any] | None = None
        if wait_res.stdout.strip():
            (cell_dir / "wait-status.json").write_text(wait_res.stdout, encoding="utf-8")
            try:
                status = json.loads(wait_res.stdout)
            except json.JSONDecodeError:
                record["last_error"] = "invalid JSON from ezh agent wait"
        if status is None:
            st_res = run_cmd(
                [ezh_bin, "agent", "status", "--session", session_name, "--json", agent_id],
                cwd=repo,
                env=env,
                timeout=15,
            )
            if st_res.returncode == 0 and st_res.stdout.strip():
                (cell_dir / "status-fallback.json").write_text(st_res.stdout, encoding="utf-8")
                try:
                    status = json.loads(st_res.stdout)
                except json.JSONDecodeError:
                    pass
        if status is not None:
            record.update(
                {
                    "state": status.get("state", "unknown") if wait_res.returncode == 0 else "timeout",
                    "model": status.get("model"),
                    "effort": status.get("effort"),
                    "turns": status.get("turns", 0),
                    "compactions": status.get("compactions", 0),
                    "context_used": status.get("context_used", 0),
                    "context_size": status.get("context_size", 0),
                    "input_tokens": status.get("input_tokens", 0),
                    "output_tokens": status.get("output_tokens", 0),
                    "thought_tokens": status.get("thought_tokens", 0),
                    "cached_read": status.get("cached_read", 0),
                    "total_tokens": status.get("total_tokens", 0),
                    "last_stop": status.get("last_stop"),
                    "last_error": status.get("last_error"),
                    "last_turn_ms": status.get("last_turn_ms"),
                    "worktree_dir": status.get("dir"),
                }
            )
        if wait_res.returncode != 0 and not record.get("last_error"):
            record["last_error"] = wait_res.stderr.strip() or f"wait exit {wait_res.returncode}"

        tr_res = run_cmd(
            [ezh_bin, "agent", "transcript", "--session", session_name, agent_id],
            cwd=repo,
            env=env,
            timeout=15,
        )
        if tr_res.returncode == 0:
            (cell_dir / "transcript.txt").write_text(tr_res.stdout, encoding="utf-8")
            tm = parse_transcript_metrics(tr_res.stdout)
            reported_compactions = int(record.get("compactions") or 0)
            record["compactions_reported"] = reported_compactions
            record["compactions"] = max(reported_compactions, tm["compactions_transcript"])
            record.update(tm)

        wt_dir = Path(record["worktree_dir"]) if record.get("worktree_dir") else None
        verify_cmd = task.get("verify_cmd")
        if wt_dir and wt_dir.exists():
            diff_text, has_diff = capture_git_diff_stat(wt_dir, base_commit)
            record["has_diff"] = has_diff
            (cell_dir / "git-diff-stat.txt").write_text(diff_text, encoding="utf-8")
            if verify_cmd:
                v_proc = subprocess.run(
                    str(verify_cmd),
                    cwd=wt_dir,
                    env=env,
                    shell=True,
                    text=True,
                    capture_output=True,
                    timeout=int(task.get("verify_timeout_s") or 180),
                )
                record["verify_exit"] = v_proc.returncode
                (cell_dir / "verify.txt").write_text(
                    f"CMD: {verify_cmd}\nRC: {v_proc.returncode}\n"
                    f"STDOUT:\n{v_proc.stdout}\nSTDERR:\n{v_proc.stderr}\n",
                    encoding="utf-8",
                )
        record["verdict"] = compute_verdict(record, bool(verify_cmd))
    except Exception as exc:
        record["last_error"] = str(exc)
        record["verdict"] = "ERROR"
        (cell_dir / "error.txt").write_text(str(exc) + "\n", encoding="utf-8")
    finally:
        record["wall_s"] = round(time.monotonic() - t0, 2)
        swap_after = get_swap_used_mb()
        record["swap_after_mb"] = swap_after
        if swap_before is not None and swap_after is not None:
            record["swap_delta_mb"] = round(swap_after - swap_before, 2)
        if agent_id and not keep_agents:
            run_cmd(
                [ezh_bin, "agent", "close", "--session", session_name, agent_id],
                cwd=repo,
                env=env,
                timeout=15,
            )

    (cell_dir / "result.json").write_text(
        json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return record


def main() -> int:
    ap = argparse.ArgumentParser(description="Run an offline ezh RPC/ACP research matrix.")
    ap.add_argument("--manifest", required=True, help="Path to matrix JSON manifest")
    ap.add_argument("--out-dir", default="", help="Override output artifact directory")
    ap.add_argument("--ezh-bin", default="", help="Path to ezh binary (default: auto)")
    ap.add_argument("--dry-run", action="store_true", help="Print plan without executing")
    args = ap.parse_args()

    manifest_path = Path(args.manifest).expanduser().resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    topic = slugify(str(manifest.get("topic") or manifest_path.stem))
    repo = expand_path(str(manifest["repo"]))
    port = int(manifest.get("port") or 8080)
    default_timeout_s = int(manifest.get("timeout_s") or 600)
    manage_server = bool(manifest.get("manage_server", False))
    stop_server_after = bool(manifest.get("stop_server_after", False))
    keep_agents = bool(manifest.get("keep_agents", False))
    configs = list(manifest.get("configs") or [])
    tasks = list(manifest.get("tasks") or [])

    if not configs or not tasks:
        print("Ошибка: в манифесте должны быть непустые configs и tasks.", file=sys.stderr)
        return 1

    # Group configs by (server_target, server_arg) to minimize model reloads.
    groups: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for cfg in configs:
        key = (str(cfg.get("server_target") or ""), str(cfg.get("server_arg") or ""))
        groups[key].append(cfg)

    env = offline_env()
    ezh_bin = args.ezh_bin or shutil.which("ezh", path=env["PATH"])
    if not ezh_bin:
        print("Ошибка: не найден бинарник ezh.", file=sys.stderr)
        return 1

    if args.dry_run:
        print(f"[dry-run] topic={topic} repo={repo} port={port} manage_server={manage_server}")
        print(f"[dry-run] ezh={ezh_bin}")
        for (target, sarg), g_cfgs in groups.items():
            print(f"[dry-run] server group: target={target or '(external)'} arg={sarg or 'default'}")
            for cfg in g_cfgs:
                for task in tasks:
                    br = f"exp/{topic}/{slugify(cfg['id'])}__{slugify(task['id'])}"
                    print(f"  - {cfg['id']} ({cfg['kind']}) x {task['id']} -> branch {br}")
        return 0

    if not repo.exists():
        print(f"Ошибка: репозиторий не найден: {repo}", file=sys.stderr)
        return 1

    base_commit_proc = run_cmd(["git", "rev-parse", "--short", "HEAD"], cwd=repo, timeout=10)
    base_commit = base_commit_proc.stdout.strip() if base_commit_proc.returncode == 0 else "HEAD"

    today = dt.date.today().isoformat()
    if args.out_dir:
        out_dir = Path(args.out_dir).expanduser().resolve()
    else:
        out_dir = REPO_ROOT / "benchmarks" / "artifacts" / f"{today}-{topic}"
        if out_dir.exists() and any(out_dir.iterdir()):
            stamp = dt.datetime.now().strftime("%H%M%S")
            out_dir = REPO_ROOT / "benchmarks" / "artifacts" / f"{today}-{topic}-{stamp}"
    out_dir.mkdir(parents=True, exist_ok=True)
    write_reproduce_md(out_dir, manifest_path, topic, repo, port, manage_server)

    session_name = slugify(f"bench-{topic}")[:48]
    start_sess = run_cmd(
        [ezh_bin, "start", "--session", session_name, "--porcelain", str(repo)],
        cwd=repo,
        env=env,
        timeout=30,
    )
    if start_sess.returncode != 0:
        print(f"Ошибка старта сессии ezh: {start_sess.stderr}", file=sys.stderr)
        return 1
    raw_session = start_sess.stdout.strip().splitlines()[-1].strip() if start_sess.stdout.strip() else ""
    if raw_session.startswith("ezh-session:"):
        raw_session = raw_session.split(":", 1)[1].strip()
    session_name = raw_session or session_name
    print(f"[matrix] session={session_name} out={out_dir} base={base_commit}")

    results: list[dict[str, Any]] = []
    try:
        for (target, sarg), g_cfgs in groups.items():
            if manage_server and target:
                print(f"[matrix] restart server: {target} port={port} arg={sarg or 'default'}")
                ctl_cmd = [str(LLM_CTL), "restart", target, str(port)]
                if sarg:
                    ctl_cmd.append(sarg)
                ctl_res = run_cmd(ctl_cmd, cwd=REPO_ROOT, env=env, timeout=120)
                if ctl_res.returncode != 0:
                    print(f"Ошибка llm-ctl restart: {ctl_res.stderr}", file=sys.stderr)
                    return 1
            for cfg in g_cfgs:
                for task in tasks:
                    print(f"[matrix] run {cfg['id']} ({cfg['kind']}) x {task['id']} ...")
                    rec = run_single_cell(
                        ezh_bin=ezh_bin,
                        session_name=session_name,
                        repo=repo,
                        base_commit=base_commit,
                        topic=topic,
                        port=port,
                        default_timeout_s=default_timeout_s,
                        keep_agents=keep_agents,
                        cfg=cfg,
                        task=task,
                        manifest_dir=manifest_path.parent,
                        out_dir=out_dir,
                        env=env,
                    )
                    results.append(rec)
                    print(
                        f"[matrix]   -> state={rec['state']} verdict={rec['verdict']} "
                        f"diff={rec['has_diff']} wall={rec['wall_s']}s turns={rec.get('turns', 0)}"
                    )
    finally:
        if manage_server and stop_server_after:
            run_cmd([str(LLM_CTL), "stop", str(port)], cwd=REPO_ROOT, env=env, timeout=30)
        run_cmd([ezh_bin, "kill", session_name], cwd=repo, env=env, timeout=15)

    (out_dir / "summary.json").write_text(
        json.dumps(
            {
                "date": today,
                "topic": topic,
                "repo": portable_path(repo),
                "base_commit": base_commit,
                "results": results,
            },
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    write_summary_md(out_dir, topic, results)
    print(f"[matrix] готово: {out_dir / 'summary.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
