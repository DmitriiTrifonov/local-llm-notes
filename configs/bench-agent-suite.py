#!/usr/bin/env python3
"""Offline local agent benchmark runner for opencode and pi (stdlib-only).

Runs 6 deterministic coding/CLI tasks in isolated /tmp workspaces against a
loopback OpenAI-compatible backend (Strata, mlx_lm.server, or llama-server).
No external network requests are allowed; enforces loopback base URLs and
isolated temporary harness configs.
"""

from __future__ import annotations

import argparse
import ipaddress
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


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


def fetch_first_model_id(base_url: str, timeout: float = 10.0) -> str:
    url = f"{base_url}/models"
    req = urllib.request.Request(url, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    models = data.get("data") or []
    if not models:
        raise RuntimeError(f"No models returned from {url}")
    model_id = models[0].get("id")
    if not model_id:
        raise RuntimeError(f"Malformed model entry from {url}: {models[0]!r}")
    return str(model_id)


def get_swap_used_mb() -> float | None:
    try:
        out = subprocess.check_output(
            ["sysctl", "-n", "vm.swapusage"], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except Exception:
        return None
    m = re.search(r"used\s*=\s*([0-9.]+)M", out)
    if not m:
        return None
    return float(m.group(1))


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# ---------------------------------------------------------------------------
# Task definitions (setup + hidden grader)
# ---------------------------------------------------------------------------

@dataclass
class TaskDef:
    task_id: str
    prompt: str
    setup: Callable[[Path], None]
    grade: Callable[[Path], tuple[bool, str]]


def _setup_fix_bug_pytest(ws: Path) -> None:
    write_text(
        ws / "calc" / "__init__.py",
        "from .core import merge_intervals, apply_discount\n",
    )
    write_text(
        ws / "calc" / "core.py",
        '''"""Small billing/scheduling utilities."""

from decimal import Decimal, ROUND_HALF_UP


def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Merge overlapping or touching closed intervals [start, end]."""
    if not intervals:
        return []
    ordered = sorted(intervals, key=lambda x: (x[0], x[1]))
    merged: list[tuple[int, int]] = [ordered[0]]
    for start, end in ordered[1:]:
        last_start, last_end = merged[-1]
        # BUG: should also merge touching intervals (start <= last_end)
        if start < last_end:
            merged[-1] = (last_start, max(last_end, end))
        else:
            merged.append((start, end))
    return merged


def apply_discount(amount: str | float, percent: str | float) -> str:
    """Apply percentage discount (0..100) and round HALF_UP to 2 decimals."""
    amt = Decimal(str(amount))
    pct = Decimal(str(percent))
    if pct < 0 or pct > 100:
        raise ValueError("percent must be between 0 and 100")
    # BUG: uses wrong sign / formula when computing discounted amount
    discounted = amt * (pct / Decimal("100"))
    return str(discounted.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
''',
    )
    write_text(
        ws / "tests" / "test_calc.py",
        '''import unittest
from calc import merge_intervals, apply_discount


class TestCalc(unittest.TestCase):
    def test_merge_overlapping(self):
        self.assertEqual(merge_intervals([(1, 3), (2, 6), (8, 10)]), [(1, 6), (8, 10)])

    def test_merge_touching(self):
        self.assertEqual(merge_intervals([(1, 3), (3, 5), (6, 7)]), [(1, 5), (6, 7)])

    def test_merge_empty(self):
        self.assertEqual(merge_intervals([]), [])

    def test_discount_basic(self):
        self.assertEqual(apply_discount("100.00", 15), "85.00")

    def test_discount_half_up(self):
        self.assertEqual(apply_discount("10.05", 50), "5.03")

    def test_discount_bounds(self):
        with self.assertRaises(ValueError):
            apply_discount("10.00", 120)


if __name__ == "__main__":
    unittest.main()
''',
    )


def _grade_fix_bug_pytest(ws: Path) -> tuple[bool, str]:
    code = r'''
import sys, unittest
sys.path.insert(0, ".")
from calc import merge_intervals, apply_discount
assert merge_intervals([]) == []
assert merge_intervals([(5, 8), (1, 3), (3, 5)]) == [(1, 8)]
assert merge_intervals([(1, 2), (4, 6), (2, 4)]) == [(1, 6)]
assert merge_intervals([(1, 10), (2, 3), (4, 5)]) == [(1, 10)]
assert apply_discount("100.00", 0) == "100.00"
assert apply_discount("100.00", 100) == "0.00"
assert apply_discount("100.00", 15) == "85.00"
assert apply_discount("10.05", 50) == "5.03"
assert apply_discount("19.99", "12.5") == "17.49"
try:
    apply_discount("10", -1)
    raise AssertionError("expected ValueError")
except ValueError:
    pass
print("OK")
'''
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=ws, capture_output=True, text=True, timeout=15
    )
    if proc.returncode == 0:
        return True, "all assertions passed"
    return False, (proc.stderr or proc.stdout).strip()[:400]


def _setup_multifile_refactor(ws: Path) -> None:
    write_text(
        ws / "app" / "__init__.py",
        "",
    )
    write_text(
        ws / "app" / "parser.py",
        '''def parse_kv(line: str) -> tuple[str, str]:
    """Parse a KEY=VALUE line."""
    key, value = line.split("=", 1)
    return key.strip().lower(), value.strip()
''',
    )
    write_text(
        ws / "app" / "formatter.py",
        '''from app.parser import parse_kv


def format_lines(lines: list[str]) -> list[str]:
    out = []
    for raw in lines:
        raw = raw.strip()
        if not raw or raw.startswith("#"):
            continue
        k, v = parse_kv(raw)
        out.append(f"{k}: {v}")
    return out
''',
    )
    write_text(
        ws / "app" / "cli.py",
        '''from app.parser import parse_kv
from app.formatter import format_lines


def run(lines: list[str]) -> str:
    return "\\n".join(format_lines(lines))


def get_key(line: str) -> str:
    return parse_kv(line)[0]
''',
    )
    write_text(
        ws / "tests" / "test_app.py",
        '''import unittest
from app.cli import run, get_key


class TestApp(unittest.TestCase):
    def test_run(self):
        self.assertEqual(run(["# c", "Host = localhost", "PORT=8080"]), "host: localhost\\nport: 8080")

    def test_get_key(self):
        self.assertEqual(get_key("Name = Alice"), "name")


if __name__ == "__main__":
    unittest.main()
''',
    )


def _grade_multifile_refactor(ws: Path) -> tuple[bool, str]:
    code = r'''
import sys
sys.path.insert(0, ".")
from app import parser
assert not hasattr(parser, "parse_kv"), "parse_kv should be removed/renamed from app.parser"
assert hasattr(parser, "parse_pair"), "parse_pair missing in app.parser"
assert parser.parse_pair(" A = 1 ") == ("a", "1")
assert parser.parse_pair(" A = 1 ", keep_case=True) == ("A", "1")
from app.formatter import format_lines
from app.cli import run, get_key
assert format_lines(["# x", "", "Host = Local"]) == ["host: Local"]
assert run(["# x", "Host = Local", "PORT=80"]) == "host: Local\nport: 80"
assert get_key("Name = Bob") == "name"
print("OK")
'''
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=ws, capture_output=True, text=True, timeout=15
    )
    if proc.returncode == 0:
        return True, "refactor contract passed"
    return False, (proc.stderr or proc.stdout).strip()[:400]


def _make_log_events() -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    endpoints = ["/api/chat", "/api/models", "/api/embed", "/api/health"]
    for i in range(1, 241):
        ep = endpoints[(i * 7) % len(endpoints)]
        status = 200
        if i % 15 == 0:
            status = 500
        elif i % 23 == 0:
            status = 502
        elif i % 19 == 0:
            status = 429
        lat = 40 + (i * 37) % 460
        if status >= 500:
            lat += 300
        events.append(
            {
                "id": i,
                "endpoint": ep,
                "status": status,
                "latency_ms": lat,
                "user": f"u{(i * 3) % 17}",
            }
        )
    return events


def _expected_log_summary(events: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(events)
    server_errors = [e for e in events if e["status"] >= 500]
    latencies = sorted(e["latency_ms"] for e in events)
    idx = math.ceil(0.95 * len(latencies)) - 1
    p95 = latencies[idx]
    counts: dict[str, int] = {}
    for e in server_errors:
        counts[e["endpoint"]] = counts.get(e["endpoint"], 0) + 1
    top_ep = max(counts.items(), key=lambda kv: (kv[1], kv[0]))[0]
    affected = len({e["user"] for e in server_errors})
    return {
        "total_events": total,
        "server_error_count": len(server_errors),
        "p95_latency_ms": p95,
        "top_error_endpoint": top_ep,
        "unique_error_users": affected,
    }


def _setup_log_analysis(ws: Path) -> None:
    events = _make_log_events()
    lines = [json.dumps(e) for e in events]
    # Add 2 blank/comment noise lines that must be ignored
    lines.insert(10, "")
    lines.insert(120, "# rotated segment")
    write_text(ws / "logs" / "events.jsonl", "\n".join(lines) + "\n")


def _grade_log_analysis(ws: Path) -> tuple[bool, str]:
    out_file = ws / "summary.json"
    if not out_file.exists():
        return False, "summary.json not found"
    try:
        actual = json.loads(out_file.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"invalid summary.json: {exc}"
    expected = _expected_log_summary(_make_log_events())
    if actual != expected:
        return False, f"mismatch: actual={actual} expected={expected}"
    return True, "summary.json exact match"


def _setup_implement_from_spec(ws: Path) -> None:
    write_text(
        ws / "SPEC.md",
        """# Spec: `config_loader.py`

Implement `load_config(defaults: dict, env: dict[str, str], prefix: str = "APP_") -> dict`
and `get_path(cfg: dict, dotted_key: str, default=None)`.

Rules for `load_config`:
1. Start from a deep copy of `defaults` (do not mutate `defaults`).
2. For each `(k, v)` in `env.items()` where `k.startswith(prefix)`:
   - Strip `prefix`, lowercase the remainder, and split on `"__"` into nested dict keys.
   - Example: `APP_DB__PORT=5432` -> `cfg["db"]["port"]`.
   - Type coercion on string `v`:
     - If `v.lower()` is `"true"` -> `True`, `"false"` -> `False`.
     - Else if `v` parses as an integer (e.g. `"-3"`, `"8080"`) -> `int(v)`.
     - Else if `v` parses as a float (contains `.` and `float(v)` succeeds) -> `float(v)`.
     - Else keep string `v`.
   - If an intermediate key does not exist or is not a dict, raise `ValueError`.
3. `get_path(cfg, "a.b.c", default=None)` traverses nested dicts by `"."` and returns `default` if any key is missing or non-dict.
""",
    )


def _grade_implement_from_spec(ws: Path) -> tuple[bool, str]:
    code = r'''
import sys
sys.path.insert(0, ".")
from config_loader import load_config, get_path

defaults = {"db": {"host": "localhost", "port": 5432, "ssl": False}, "rate": 1.0, "name": "demo"}
env = {
    "OTHER_X": "999",
    "APP_DB__PORT": "6432",
    "APP_DB__SSL": "true",
    "APP_RATE": "0.25",
    "APP_NAME": "prod",
    "APP_RETRY": "-2",
}
cfg = load_config(defaults, env, prefix="APP_")
assert defaults["db"]["port"] == 5432, "defaults was mutated"
assert cfg["db"]["host"] == "localhost"
assert cfg["db"]["port"] == 6432 and type(cfg["db"]["port"]) is int
assert cfg["db"]["ssl"] is True
assert cfg["rate"] == 0.25 and type(cfg["rate"]) is float
assert cfg["name"] == "prod"
assert cfg["retry"] == -2 and type(cfg["retry"]) is int
assert "other_x" not in cfg
assert get_path(cfg, "db.port") == 6432
assert get_path(cfg, "db.missing", "fallback") == "fallback"
assert get_path(cfg, "name.sub", "fallback") == "fallback"
try:
    load_config({"a": 1}, {"APP_A__B": "2"})
    raise AssertionError("expected ValueError for non-dict intermediate")
except ValueError:
    pass
print("OK")
'''
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=ws, capture_output=True, text=True, timeout=15
    )
    if proc.returncode == 0:
        return True, "spec assertions passed"
    return False, (proc.stderr or proc.stdout).strip()[:400]


def _setup_git_history_fix(ws: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=ws, check=True, capture_output=True, text=True)

    git("init")
    git("config", "user.email", "bench@local")
    git("config", "user.name", "Bench")
    write_text(
        ws / "stats.py",
        '''def moving_average(values: list[float], window: int) -> list[float]:
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        return []
    return [
        sum(values[i : i + window]) / window
        for i in range(len(values) - window + 1)
    ]
''',
    )
    git("add", "stats.py")
    git("commit", "-m", "initial moving_average")

    # Introduce regression (off-by-one)
    write_text(
        ws / "stats.py",
        '''def moving_average(values: list[float], window: int) -> list[float]:
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        return []
    return [
        sum(values[i : i + window]) / window
        for i in range(len(values) - window)
    ]
''',
    )
    git("add", "stats.py")
    git("commit", "-m", "refactor loop bounds")

    # Add a new feature that MUST be preserved
    write_text(
        ws / "stats.py",
        '''def moving_average(values: list[float], window: int) -> list[float]:
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        return []
    return [
        sum(values[i : i + window]) / window
        for i in range(len(values) - window)
    ]


def weighted_average(values: list[float], weights: list[float]) -> float:
    if not values or len(values) != len(weights):
        raise ValueError("values and weights must be non-empty and same length")
    total_w = sum(weights)
    if total_w == 0:
        raise ValueError("sum of weights must be non-zero")
    return sum(v * w for v, w in zip(values, weights)) / total_w
''',
    )
    git("add", "stats.py")
    git("commit", "-m", "add weighted_average")


def _grade_git_history_fix(ws: Path) -> tuple[bool, str]:
    code = r'''
import sys
sys.path.insert(0, ".")
from stats import moving_average, weighted_average
assert moving_average([1, 2, 3, 4], 2) == [1.5, 2.5, 3.5]
assert moving_average([10, 20], 2) == [15.0]
assert moving_average([1], 2) == []
assert abs(weighted_average([10, 20], [1, 3]) - 17.5) < 1e-9
print("OK")
'''
    proc = subprocess.run(
        [sys.executable, "-c", code], cwd=ws, capture_output=True, text=True, timeout=15
    )
    if proc.returncode == 0:
        return True, "regression fixed and feature preserved"
    return False, (proc.stderr or proc.stdout).strip()[:400]


def _setup_json_migration(ws: Path) -> None:
    files = {
        "a.json": {"id": 1, "title": "Отчёт о продажах", "owner": "Алиса", "tags": ["q4", "финансы"]},
        "b.json": {"id": 2, "title": "Миграция базы", "owner": "Борис"},
        "c.json": {"id": 3, "title": "Бенчмарк MLX", "owner": "Вера", "tags": []},
        "d.json": {"id": 4, "title": "План релиза", "owner": "Глеб", "tags": ["ops", "metal"]},
        "e.json": {"id": 5, "title": "Документация API", "owner": "Дина", "tags": ["docs"]},
    }
    for name, obj in files.items():
        write_text(ws / "data" / name, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _grade_json_migration(ws: Path) -> tuple[bool, str]:
    expected_items = {
        "a.json": {"schema_version": 2, "id": 1, "meta": {"title": "Отчёт о продажах", "owner": "Алиса"}, "tags": ["q4", "финансы"]},
        "b.json": {"schema_version": 2, "id": 2, "meta": {"title": "Миграция базы", "owner": "Борис"}, "tags": []},
        "c.json": {"schema_version": 2, "id": 3, "meta": {"title": "Бенчмарк MLX", "owner": "Вера"}, "tags": []},
        "d.json": {"schema_version": 2, "id": 4, "meta": {"title": "План релиза", "owner": "Глеб"}, "tags": ["ops", "metal"]},
        "e.json": {"schema_version": 2, "id": 5, "meta": {"title": "Документация API", "owner": "Дина"}, "tags": ["docs"]},
    }
    for name, exp in expected_items.items():
        p = ws / "data" / name
        if not p.exists():
            return False, f"missing {name}"
        raw = p.read_text(encoding="utf-8")
        try:
            actual = json.loads(raw)
        except Exception as exc:
            return False, f"invalid json in {name}: {exc}"
        if actual != exp:
            return False, f"{name} mismatch: {actual} != {exp}"
    rep_path = ws / "migration_report.json"
    if not rep_path.exists():
        return False, "migration_report.json missing"
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    if rep.get("migrated_count") != 5 or sorted(rep.get("files", [])) != sorted(expected_items.keys()):
        return False, f"migration_report.json mismatch: {rep}"
    return True, "all 5 JSON files and report match"


TASKS: list[TaskDef] = [
    TaskDef(
        task_id="fix_bug_pytest",
        prompt=(
            "Fix the bugs in `calc/core.py` so that all tests in `tests/test_calc.py` pass. "
            "Run `python3 -m unittest` to verify. Keep your response brief."
        ),
        setup=_setup_fix_bug_pytest,
        grade=_grade_fix_bug_pytest,
    ),
    TaskDef(
        task_id="multifile_refactor",
        prompt=(
            "Refactor `app/parser.py`: rename `parse_kv(line: str)` to "
            "`parse_pair(line: str, keep_case: bool = False) -> tuple[str, str]`. "
            "When `keep_case=True`, preserve the key's original case; otherwise lowercase it. "
            "Update all imports and callers across `app/formatter.py` and `app/cli.py`, "
            "remove `parse_kv`, and verify with `python3 -m unittest`."
        ),
        setup=_setup_multifile_refactor,
        grade=_grade_multifile_refactor,
    ),
    TaskDef(
        task_id="log_analysis_cli",
        prompt=(
            "Analyze `logs/events.jsonl` (ignore blank lines and lines starting with `#`). "
            "Write `summary.json` in the workspace root with exact integer/string fields:\n"
            "- `total_events`: total number of JSON event lines\n"
            "- `server_error_count`: events where `status >= 500`\n"
            "- `p95_latency_ms`: 95th percentile of `latency_ms` across all events using "
            "nearest-rank `sorted_latencies[math.ceil(0.95 * n) - 1]`\n"
            "- `top_error_endpoint`: endpoint with the most `status >= 500` events\n"
            "- `unique_error_users`: number of unique `user` values among `status >= 500` events"
        ),
        setup=_setup_log_analysis,
        grade=_grade_log_analysis,
    ),
    TaskDef(
        task_id="implement_from_spec",
        prompt=(
            "Read `SPEC.md` and implement `config_loader.py` in the workspace root exactly "
            "following the specification. Write and run a quick check script (remove any temp "
            "script afterward if you like, or keep `config_loader.py` clean)."
        ),
        setup=_setup_implement_from_spec,
        grade=_grade_implement_from_spec,
    ),
    TaskDef(
        task_id="git_history_fix",
        prompt=(
            "Check the git history of `stats.py`. A regression was introduced in `moving_average`, "
            "and later `weighted_average` was added. Fix `moving_average` to match its original "
            "behavior while keeping `weighted_average` intact, and verify both functions work."
        ),
        setup=_setup_git_history_fix,
        grade=_grade_git_history_fix,
    ),
    TaskDef(
        task_id="json_schema_migration",
        prompt=(
            "Migrate all JSON files in `data/` from schema v1 to v2 in-place (preserve UTF-8 "
            "characters, do not ascii-escape Russian text). Each file must have exactly:\n"
            "`{\"schema_version\": 2, \"id\": <id>, \"meta\": {\"title\": <title>, \"owner\": <owner>}, \"tags\": <tags or []>}`.\n"
            "Also write `migration_report.json` in the workspace root with:\n"
            "`{\"migrated_count\": <int>, \"files\": [\"a.json\", ...]}` (sorted basenames)."
        ),
        setup=_setup_json_migration,
        grade=_grade_json_migration,
    ),
]


# ---------------------------------------------------------------------------
# Harness runners & event parsers
# ---------------------------------------------------------------------------

def parse_pi_events(stdout: str) -> dict[str, Any]:
    turns = 0
    tool_calls = 0
    tool_errors = 0
    tokens_in = 0
    tokens_out = 0
    tokens_cached = 0
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            evt = json.loads(line)
        except json.JSONDecodeError:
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
    return {
        "turns": turns,
        "tool_calls": tool_calls,
        "tool_errors": tool_errors,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tokens_cached": tokens_cached,
    }


def parse_opencode_events(stdout: str) -> dict[str, Any]:
    turns = 0
    tool_calls = 0
    tool_errors = 0
    tokens_in = 0
    tokens_out = 0
    tokens_cached = 0
    seen_step_ids: set[str] = set()
    for line in stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            evt = json.loads(line)
        except json.JSONDecodeError:
            continue
        etype = evt.get("type")
        part = evt.get("part") or {}
        if etype == "tool_use":
            tool_calls += 1
            state = part.get("state") or {}
            if state.get("status") == "error":
                tool_errors += 1
        elif etype == "step_finish":
            sid = str(part.get("id") or f"step-{turns}")
            if sid not in seen_step_ids:
                seen_step_ids.add(sid)
                turns += 1
            tok = part.get("tokens") or {}
            tokens_in += int(tok.get("input", 0) or 0)
            tokens_out += int(tok.get("output", 0) or 0)
            cache = tok.get("cache") or {}
            tokens_cached += int(cache.get("read", 0) or 0)
    return {
        "turns": turns,
        "tool_calls": tool_calls,
        "tool_errors": tool_errors,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "tokens_cached": tokens_cached,
    }


def build_pi_env_and_cmd(
    cfg_dir: Path, base_url: str, model_id: str, prompt: str
) -> tuple[list[str], dict[str, str]]:
    models_json = {
        "providers": {
            "local": {
                "baseUrl": base_url,
                "api": "openai-completions",
                "apiKey": "local-offline",
                "models": [
                    {
                        "id": model_id,
                        "name": model_id,
                        "reasoning": True,
                        "input": ["text"],
                        "contextWindow": 32768,
                        "maxTokens": 8192,
                        "compat": {
                            "supportsDeveloperRole": False,
                            "supportsReasoningEffort": False,
                        },
                    }
                ],
            }
        }
    }
    write_text(cfg_dir / "models.json", json.dumps(models_json, indent=2))
    env = os.environ.copy()
    env.update(
        {
            "PI_CODING_AGENT_DIR": str(cfg_dir),
            "PI_OFFLINE": "1",
            "PI_TELEMETRY": "0",
            "HF_HUB_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "OPENAI_API_KEY": "local-offline",
        }
    )
    cmd = [
        "pi",
        "--offline",
        "--no-extensions",
        "--no-mcp",
        "--no-skills",
        "--no-prompt-templates",
        "--no-themes",
        "--no-context-files",
        "--no-session",
        "--provider",
        "local",
        "--model",
        model_id,
        "--mode",
        "json",
        "-p",
        prompt,
    ]
    return cmd, env


def build_opencode_env_and_cmd(
    cfg_dir: Path, base_url: str, model_id: str, prompt: str
) -> tuple[list[str], dict[str, str]]:
    opencode_cfg = {
        "$schema": "https://opencode.ai/config.json",
        "model": f"local/{model_id}",
        "small_model": f"local/{model_id}",
        "provider": {
            "local": {
                "npm": "@ai-sdk/openai-compatible",
                "name": "Local Offline",
                "options": {
                    "baseURL": base_url,
                    "apiKey": "local-offline",
                },
                "models": {
                    model_id: {
                        "name": model_id,
                        "limit": {
                            "context": 32768,
                            "output": 8192,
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
    cfg_path = cfg_dir / "opencode.json"
    write_text(cfg_path, json.dumps(opencode_cfg, indent=2))
    env = os.environ.copy()
    env.update(
        {
            "OPENCODE_CONFIG": str(cfg_path),
            "OPENCODE_DISABLE_AUTOUPDATE": "1",
            "OPENCODE_DISABLE_LSP_DOWNLOAD": "1",
            "HF_HUB_OFFLINE": "1",
            "HF_HUB_DISABLE_TELEMETRY": "1",
            "OPENAI_API_KEY": "local-offline",
        }
    )
    cmd = [
        "opencode",
        "run",
        "--standalone",
        "--format",
        "json",
        "--auto",
        "--archived",
        "-m",
        f"local/{model_id}",
        prompt,
    ]
    return cmd, env


def run_task(
    task: TaskDef,
    harness: str,
    backend: str,
    base_url: str,
    model_id: str,
    timeout_s: int,
    root_tmp: Path,
    raw_out_dir: Path | None,
) -> dict[str, Any]:
    ws = root_tmp / f"ws-{task.task_id}"
    cfg_dir = root_tmp / f"cfg-{task.task_id}"
    ws.mkdir(parents=True, exist_ok=True)
    cfg_dir.mkdir(parents=True, exist_ok=True)
    task.setup(ws)

    if harness == "pi":
        cmd, env = build_pi_env_and_cmd(cfg_dir, base_url, model_id, task.prompt)
        parser = parse_pi_events
    elif harness == "opencode":
        cmd, env = build_opencode_env_and_cmd(cfg_dir, base_url, model_id, task.prompt)
        parser = parse_opencode_events
    else:
        raise ValueError(f"Unknown harness: {harness}")

    swap_before = get_swap_used_mb()
    t0 = time.monotonic()
    timed_out = False
    stdout = ""
    stderr = ""
    exit_code = -1
    try:
        proc = subprocess.run(
            cmd,
            cwd=ws,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout_s,
        )
        stdout = proc.stdout or ""
        stderr = proc.stderr or ""
        exit_code = proc.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        stdout = (exc.stdout.decode("utf-8", "replace") if isinstance(exc.stdout, bytes) else exc.stdout) or ""
        stderr = (exc.stderr.decode("utf-8", "replace") if isinstance(exc.stderr, bytes) else exc.stderr) or ""

    wall_s = time.monotonic() - t0
    swap_after = get_swap_used_mb()
    swap_delta = (
        round(swap_after - swap_before, 2)
        if swap_before is not None and swap_after is not None
        else None
    )

    passed, grade_detail = task.grade(ws)
    metrics = parser(stdout)

    if raw_out_dir is not None:
        write_text(raw_out_dir / f"{task.task_id}.stdout.jsonl", stdout)
        if stderr.strip():
            write_text(raw_out_dir / f"{task.task_id}.stderr.txt", stderr)

    return {
        "backend": backend,
        "harness": harness,
        "model": model_id,
        "task_id": task.task_id,
        "passed": passed,
        "grade_detail": grade_detail,
        "timed_out": timed_out,
        "exit_code": exit_code,
        "wall_s": round(wall_s, 2),
        "swap_before_mb": swap_before,
        "swap_after_mb": swap_after,
        "swap_delta_mb": swap_delta,
        **metrics,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Offline agent benchmark suite (opencode / pi).")
    ap.add_argument("--harness", choices=["pi", "opencode"], required=True)
    ap.add_argument("--backend", required=True, help="Label e.g. strata, mlx, llama")
    ap.add_argument("--base-url", default="http://127.0.0.1:8080/v1")
    ap.add_argument("--model", default="", help="Model ID (auto-detected from /v1/models if omitted)")
    ap.add_argument("--task", action="append", default=[], help="Run only specific task_id(s)")
    ap.add_argument("--timeout", type=int, default=180, help="Per-task timeout seconds")
    ap.add_argument("--out", default="", help="Output directory for JSON/JSONL artifacts")
    ap.add_argument("--keep-tmp", action="store_true", help="Keep temporary workspaces")
    args = ap.parse_args()

    base_url = ensure_loopback(args.base_url)
    model_id = args.model or fetch_first_model_id(base_url)
    selected = [t for t in TASKS if not args.task or t.task_id in args.task]
    if not selected:
        print(f"No matching tasks for {args.task}", file=sys.stderr)
        return 2

    out_dir = Path(args.out).resolve() if args.out else None
    raw_dir = (out_dir / "events") if out_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)
        raw_dir.mkdir(parents=True, exist_ok=True)

    root_tmp = Path(tempfile.mkdtemp(prefix=f"agent-bench-{args.backend}-{args.harness}-"))
    print(f"# backend={args.backend} harness={args.harness} model={model_id} url={base_url}")
    print(f"# tasks={len(selected)} timeout={args.timeout}s tmp={root_tmp}")

    results: list[dict[str, Any]] = []
    try:
        for task in selected:
            r = run_task(
                task=task,
                harness=args.harness,
                backend=args.backend,
                base_url=base_url,
                model_id=model_id,
                timeout_s=args.timeout,
                root_tmp=root_tmp,
                raw_out_dir=raw_dir,
            )
            results.append(r)
            status = "PASS" if r["passed"] else ("TIMEOUT" if r["timed_out"] else "FAIL")
            print(
                f"  [{status}] {r['task_id']:<22} wall={r['wall_s']:6.2f}s "
                f"turns={r['turns']:2d} tools={r['tool_calls']:2d} errs={r['tool_errors']:2d} "
                f"tok={r['tokens_in']}/{r['tokens_out']} cache={r['tokens_cached']} "
                f"swap_d={r['swap_delta_mb']}MB | {r['grade_detail']}"
            )
            if out_dir:
                with (out_dir / "results.jsonl").open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    finally:
        if not args.keep_tmp:
            shutil.rmtree(root_tmp, ignore_errors=True)

    passed_n = sum(1 for r in results if r["passed"])
    summary = {
        "backend": args.backend,
        "harness": args.harness,
        "model": model_id,
        "base_url": base_url,
        "tasks_total": len(results),
        "tasks_passed": passed_n,
        "pass_rate": round(passed_n / len(results), 4) if results else 0.0,
        "total_wall_s": round(sum(r["wall_s"] for r in results), 2),
        "total_turns": sum(r["turns"] for r in results),
        "total_tool_calls": sum(r["tool_calls"] for r in results),
        "total_tool_errors": sum(r["tool_errors"] for r in results),
        "total_tokens_in": sum(r["tokens_in"] for r in results),
        "total_tokens_out": sum(r["tokens_out"] for r in results),
        "total_tokens_cached": sum(r["tokens_cached"] for r in results),
        "max_swap_after_mb": max(
            (r["swap_after_mb"] for r in results if r["swap_after_mb"] is not None), default=None
        ),
        "results": results,
    }
    print(
        f"# SUMMARY: {passed_n}/{len(results)} ({summary['pass_rate']*100:.1f}%) "
        f"wall={summary['total_wall_s']:.2f}s turns={summary['total_turns']} "
        f"tools={summary['total_tool_calls']} errs={summary['total_tool_errors']}"
    )
    if out_dir:
        write_text(out_dir / "summary.json", json.dumps(summary, ensure_ascii=False, indent=2) + "\n")
    return 0 if passed_n == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
