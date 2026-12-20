#!/usr/bin/env python3
"""
Офлайн-раннер практической оценки качества локальных LLM (Eval Suite v1, 16 задач).

Особенности:
- Только стандартная библиотека Python 3 (0 внешних зависимостей).
- Строго loopback (127.0.0.1 / localhost / ::1).
- 100% автоматическая проверка: subprocess unit-тесты для Python, in-memory sqlite3 для SQL,
  строгие IFEval-проверки (включая русский язык), точные ответы по математике/логике,
  извлечение фактов и diff конфигов.
- Поддерживает thinking-модели (отдельно фиксирует reasoning_content и финальный content).
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import http.client
import io
import json
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable


LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def ensure_loopback(base_url: str) -> urllib.parse.ParseResult:
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported scheme: {base_url}")
    host = (parsed.hostname or "").lower()
    if host not in LOOPBACK_HOSTS:
        raise ValueError(f"Refusing non-loopback host '{host}'. Only offline local servers allowed.")
    return parsed


def detect_model(base_url: str) -> str:
    req = urllib.request.Request(f"{base_url.rstrip('/')}/v1/models", method="GET")
    with urllib.request.urlopen(req, timeout=10.0) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    models = data.get("data") or []
    if not models:
        raise RuntimeError("/v1/models returned empty list")
    return str(models[0].get("id") or "default")


def call_chat_completion(
    parsed_url: urllib.parse.ParseResult,
    model: str,
    system_prompt: str,
    user_prompt: str,
    max_tokens: int,
    temperature: float,
    disable_thinking: bool,
    timeout: float = 300.0,
) -> dict[str, Any]:
    host = parsed_url.hostname or "127.0.0.1"
    port = parsed_url.port or (443 if parsed_url.scheme == "https" else 80)
    path = f"{parsed_url.path.rstrip('/')}/v1/chat/completions"

    payload: dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": False,
    }
    if disable_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}

    conn_cls = (
        http.client.HTTPSConnection if parsed_url.scheme == "https" else http.client.HTTPConnection
    )
    conn = conn_cls(host, port, timeout=timeout)
    t0 = time.perf_counter()
    try:
        conn.request(
            "POST",
            path,
            body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "Connection": "close"},
        )
        resp = conn.getresponse()
        raw = resp.read().decode("utf-8", errors="replace")
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}: {raw[:400]}")
    finally:
        conn.close()
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

    data = json.loads(raw)
    msg = (data.get("choices") or [{}])[0].get("message") or {}
    finish_reason = (data.get("choices") or [{}])[0].get("finish_reason")
    content = msg.get("content") or ""
    reasoning = msg.get("reasoning_content") or msg.get("reasoning") or ""

    # Если сервер встроил <think>...</think> прямо в content, аккуратно разделим
    if not reasoning and "<think>" in content and "</think>" in content:
        m = re.search(r"<think>(.*?)</think>\s*(.*)", content, re.DOTALL)
        if m:
            reasoning = m.group(1).strip()
            content = m.group(2).strip()

    usage = data.get("usage") or {}
    return {
        "content": content.strip(),
        "reasoning": reasoning.strip(),
        "finish_reason": finish_reason,
        "prompt_tokens": usage.get("prompt_tokens"),
        "completion_tokens": usage.get("completion_tokens"),
        "elapsed_ms": elapsed_ms,
    }


# ---------------- Helpers для автопроверки ----------------


def extract_code_block(text: str, lang_hint: str = "") -> str:
    pattern = rf"```(?:{lang_hint}|[a-zA-Z0-9_+-]*)?\s*\n(.*?)```"
    matches = re.findall(pattern, text, re.DOTALL)
    if matches:
        return matches[-1].strip()
    return text.strip()


def extract_json_object(text: str) -> Any:
    cleaned = extract_code_block(text, "json")
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
        if m:
            return json.loads(m.group(1))
        raise


def run_python_tests(solution_code: str, test_code: str, timeout: float = 5.0) -> tuple[bool, str]:
    full_script = f"{solution_code}\n\n# --- TESTS ---\n{test_code}\nprint('ALL_TESTS_PASSED')\n"
    with tempfile.NamedTemporaryFile("w", suffix=".py", encoding="utf-8", delete=False) as tf:
        tf.write(full_script)
        path = Path(tf.name)
    try:
        proc = subprocess.run(
            [sys.executable, str(path)],
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        if proc.returncode == 0 and "ALL_TESTS_PASSED" in proc.stdout:
            return True, "ok"
        err = (proc.stderr or proc.stdout).strip().splitlines()
        return False, " | ".join(err[-3:]) if err else f"rc={proc.returncode}"
    except subprocess.TimeoutExpired:
        return False, "timeout"
    finally:
        path.unlink(missing_ok=True)


# ---------------- Верификаторы 16 задач ----------------


def verify_lru_cache(out: str) -> tuple[bool, str]:
    code = extract_code_block(out, "python")
    tests = """
c = LRUCache(2)
assert c.get(1) == -1
c.put(1, 10)
c.put(2, 20)
assert c.get(1) == 10
c.put(3, 30)  # evicts 2
assert c.get(2) == -1
assert c.get(3) == 30
c.put(1, 100)  # update existing & refresh recency
c.put(4, 40)   # evicts 3
assert c.get(3) == -1
assert c.get(1) == 100
assert c.get(4) == 40
c1 = LRUCache(1)
c1.put(5, 50)
c1.put(6, 60)
assert c1.get(5) == -1 and c1.get(6) == 60
# Stress check
big = LRUCache(50)
for i in range(500):
    big.put(i, i * 2)
assert big.get(449) == -1 and big.get(450) == 900 and big.get(499) == 998
"""
    return run_python_tests(code, tests)


def verify_merge_intervals(out: str) -> tuple[bool, str]:
    code = extract_code_block(out, "python")
    tests = """
assert merge_and_gaps([]) == ([], [])
assert merge_and_gaps([(5, 10)]) == ([(5, 10)], [])
assert merge_and_gaps([(8, 10), (1, 3), (3, 5), (2, 4), (12, 15)]) == (
    [(1, 5), (8, 10), (12, 15)],
    [(5, 8), (10, 12)],
)
assert merge_and_gaps([(1, 10), (2, 3), (4, 5)]) == ([(1, 10)], [])
assert merge_and_gaps([(10, 20), (1, 2), (2, 5)]) == ([(1, 5), (10, 20)], [(5, 10)])
"""
    return run_python_tests(code, tests)


def verify_expr_eval(out: str) -> tuple[bool, str]:
    code = extract_code_block(out, "python")
    if re.search(r"\b(eval|exec|compile|literal_eval)\s*\(", code):
        return False, "forbidden eval/exec/compile used"
    tests = """
import math
cases = [
    ("2 + 3 * 4", 14.0),
    ("(2 + 3) * 4", 20.0),
    ("-3 * (2 + 4) - 5 / 2", -20.5),
    ("10 - 3 - 2", 5.0),
    ("20 / 4 / 2", 2.5),
    ("-(1 + 2 * (3 - 5))", 3.0),
    ("  3.5 * 2 + (-1.5) ", 5.5),
    ("--4 + 1", 5.0),
]
for expr, exp in cases:
    got = eval_expr(expr)
    assert math.isclose(got, exp, rel_tol=1e-9, abs_tol=1e-9), f"{expr}: got {got}, expected {exp}"
"""
    return run_python_tests(code, tests)


def verify_topo_sort(out: str) -> tuple[bool, str]:
    code = extract_code_block(out, "python")
    tests = """
assert lex_toposort(["c", "a", "b"], [("b", "a")]) == ["b", "a", "c"]
assert lex_toposort(["a", "b", "c", "d"], [("a", "c"), ("b", "c"), ("c", "d"), ("a", "c")]) == ["a", "b", "c", "d"]
assert lex_toposort(["a", "b", "c"], [("a", "b"), ("b", "c"), ("c", "a")]) is None
assert lex_toposort(["z", "y", "x"], []) == ["x", "y", "z"]
assert lex_toposort(["a", "b", "c", "d"], [("d", "b"), ("c", "a"), ("b", "a")]) == ["c", "d", "b", "a"]
"""
    return run_python_tests(code, tests)


def verify_bugfix_billing(out: str) -> tuple[bool, str]:
    code = extract_code_block(out, "python")
    tests = """
import copy
items = [
    {"sku": "A", "price_cents": 1000, "qty": 2},
    {"sku": "B", "price_cents": 500, "qty": 1},
]
coupons = [
    {"type": "percent", "value": 10},
    {"type": "fixed", "value": 500},
]
items_orig = copy.deepcopy(items)
coupons_orig = copy.deepcopy(coupons)
# Subtotal = 2500 -> fixed 500 => 2000 -> 10% off => 1800
assert calculate_total_cents(items, coupons) == 1800
assert items == items_orig, "input items mutated"
assert coupons == coupons_orig, "input coupons mutated"
# Fixed exceeds subtotal -> clamp to 0
assert calculate_total_cents([{"sku": "X", "price_cents": 300, "qty": 1}], [{"type": "fixed", "value": 500}]) == 0
# Rounding half-up on integer cents: subtotal 1005, 10% off = 904.5 -> 905
assert calculate_total_cents([{"sku": "Y", "price_cents": 1005, "qty": 1}], [{"type": "percent", "value": 10}]) == 905
# Default empty coupons (no mutable default leak)
assert calculate_total_cents([{"sku": "Z", "price_cents": 400, "qty": 2}]) == 800
"""
    return run_python_tests(code, tests)


def verify_sql_analytics(out: str) -> tuple[bool, str]:
    sql = extract_code_block(out, "sql").strip()
    if sql.endswith(";"):
        sql = sql[:-1].strip()
    if not sql.lower().startswith(("select", "with")):
        return False, "query must start with SELECT or WITH"

    conn = sqlite3.connect(":memory:")
    try:
        cur = conn.cursor()
        cur.executescript(
            """
            CREATE TABLE customers (id INTEGER PRIMARY KEY, name TEXT, tier TEXT);
            CREATE TABLE orders (id INTEGER PRIMARY KEY, customer_id INTEGER, region TEXT, amount INTEGER, created_at TEXT);
            INSERT INTO customers VALUES
              (1, 'Alice', 'pro'),
              (2, 'Bob', 'free'),
              (3, 'Clara', 'pro'),
              (4, 'David', 'pro'),
              (5, 'Eva', 'pro');
            INSERT INTO orders VALUES
              (1, 2, 'EU', 900, '2026-03-01'),   -- free tier (must ignore)
              (2, 1, 'EU', 300, '2026-01-15'),
              (3, 1, 'EU', 250, '2026-06-10'),   -- Alice EU 2026 = 550
              (4, 3, 'EU', 400, '2026-02-20'),   -- Clara EU 2026 = 400
              (5, 3, 'EU', 500, '2025-12-31'),   -- 2025 (must ignore)
              (6, 4, 'US', 500, '2026-05-01'),   -- David US 2026 = 500 (tie with Eva -> David wins alphabetically)
              (7, 5, 'US', 200, '2026-04-01'),
              (8, 5, 'US', 300, '2026-08-01'),   -- Eva US 2026 = 500
              (9, 1, 'APAC', 700, '2026-09-09'); -- Alice APAC 2026 = 700
            """
        )
        rows = cur.execute(sql).fetchall()
        expected = [
            ("APAC", "Alice", 700),
            ("EU", "Alice", 550),
            ("US", "David", 500),
        ]
        if rows == expected:
            return True, "ok"
        return False, f"got {rows}, expected {expected}"
    except Exception as exc:
        return False, f"sqlite error: {exc}"
    finally:
        conn.close()


def verify_ifeval_strict_json(out: str) -> tuple[bool, str]:
    raw = out.strip()
    if "```" in raw:
        return False, "contains markdown fence"
    try:
        data = json.loads(raw)
    except Exception as exc:
        return False, f"invalid raw JSON: {exc}"
    if not isinstance(data, list) or len(data) != 3:
        return False, "must be a JSON list of length 3"
    req_keys = {"name", "cores", "ram_gb", "tags"}
    cores_list = []
    ram_sum = 0
    for item in data:
        if not isinstance(item, dict) or set(item.keys()) != req_keys:
            return False, f"wrong keys: {item}"
        if not isinstance(item["name"], str) or not item["name"]:
            return False, "invalid name"
        if not isinstance(item["cores"], int) or isinstance(item["cores"], bool):
            return False, "cores not int"
        if not isinstance(item["ram_gb"], int) or isinstance(item["ram_gb"], bool):
            return False, "ram_gb not int"
        if not isinstance(item["tags"], list) or len(item["tags"]) != 2 or not all(isinstance(t, str) for t in item["tags"]):
            return False, "tags must be list of 2 strings"
        cores_list.append(item["cores"])
        ram_sum += item["ram_gb"]
    if ram_sum != 192:
        return False, f"ram_gb sum={ram_sum}, expected 192"
    if not (cores_list[0] < cores_list[1] < cores_list[2]):
        return False, f"cores not strictly ascending: {cores_list}"
    return True, "ok"


def verify_ifeval_russian(out: str) -> tuple[bool, str]:
    lines = [ln.strip() for ln in out.strip().splitlines() if ln.strip()]
    if len(lines) != 5:
        return False, f"expected 5 non-empty lines (4 bullets + Итог:), got {len(lines)}"
    if not all(ln.startswith("- ") for ln in lines[:4]):
        return False, "first 4 lines must start with '- '"
    if not lines[4].startswith("Итог:"):
        return False, "5th line must start with 'Итог:'"
    if "Flash Attention" not in out:
        return False, "missing exact phrase 'Flash Attention'"
    lower = out.lower()
    for banned in ("облако", "облач", "телеметр"):
        if banned in lower:
            return False, f"contains forbidden word root '{banned}'"
    words = re.findall(r"[A-Za-zА-Яа-яЁё0-9_-]+", out)
    if not (45 <= len(words) <= 95):
        return False, f"word count={len(words)}, expected 45..95"
    return True, f"ok ({len(words)} words)"


def verify_ifeval_csv(out: str) -> tuple[bool, str]:
    raw = out.strip()
    if "```" in raw:
        return False, "contains markdown fence"
    rows = list(csv.reader(io.StringIO(raw)))
    expected = [
        ["sku", "qty", "unit_price", "total"],
        ["GPU-02", "2", "1200", "2400"],
        ["RAM-04", "4", "450", "1800"],
        ["SSD-01", "5", "210", "1050"],
        ["FAN-03", "6", "40", "240"],
    ]
    if rows == expected:
        return True, "ok"
    return False, f"got {rows}"


def verify_ifeval_tool_call(out: str) -> tuple[bool, str]:
    try:
        data = extract_json_object(out)
    except Exception as exc:
        return False, f"json parse error: {exc}"
    expected = {
        "tool": "query_metrics",
        "arguments": {
            "service": "auth-api",
            "metric": "latency_p95",
            "window_minutes": 30,
            "step_seconds": 60,
        },
    }
    if data == expected:
        return True, "ok"
    return False, f"got {data}"


def verify_math_combinatorics(out: str) -> tuple[bool, str]:
    expected = sum(
        1 for n in range(1000, 10000) if n % 7 == 0 and sum(int(d) for d in str(n)) == 14
    )
    m = re.search(r"FINAL\s*:\s*(\d+)", out)
    if not m:
        return False, "missing 'FINAL: <int>'"
    got = int(m.group(1))
    if got == expected:
        return True, f"ok ({got})"
    return False, f"got {got}, expected {expected}"


def verify_math_bayes(out: str) -> tuple[bool, str]:
    m = re.search(r"FINAL\s*:\s*(\d+\s*/\s*\d+)", out)
    if not m:
        return False, "missing 'FINAL: a/b'"
    got = re.sub(r"\s+", "", m.group(1))
    if got == "96/341":
        return True, "ok (96/341)"
    return False, f"got {got}, expected 96/341"


def verify_logic_constraints(out: str) -> tuple[bool, str]:
    try:
        data = extract_json_object(out)
    except Exception as exc:
        return False, f"json parse error: {exc}"
    expected = {
        "Алиса": {"engine": "MLX", "quant": "Q4"},
        "Борис": {"engine": "llama.cpp", "quant": "Q8"},
        "Вера": {"engine": "Strata", "quant": "Q6"},
        "Глеб": {"engine": "vLLM", "quant": "Q5"},
    }
    if data == expected:
        return True, "ok"
    return False, f"got {data}"


def verify_logic_code_trace(out: str) -> tuple[bool, str]:
    m = re.search(r"FINAL\s*:\s*(\[[^\]]+\])", out)
    if not m:
        return False, "missing 'FINAL: [...]'"
    try:
        got = json.loads(m.group(1))
    except Exception as exc:
        return False, f"parse list error: {exc}"
    expected = [12, 13, 14, 99]
    if got == expected:
        return True, "ok"
    return False, f"got {got}, expected {expected}"


def verify_extract_ru_spec(out: str) -> tuple[bool, str]:
    try:
        data = extract_json_object(out)
    except Exception as exc:
        return False, f"json parse error: {exc}"
    expected = {
        "host": "127.0.0.1",
        "port": 8089,
        "ctx_size": 65536,
        "kv_type": "q8_0",
        "wired_limit_mb": 40960,
    }
    if data == expected:
        return True, "ok"
    return False, f"got {data}"


def verify_extract_config_diff(out: str) -> tuple[bool, str]:
    try:
        data = extract_json_object(out)
    except Exception as exc:
        return False, f"json parse error: {exc}"
    expected = {
        "changed": ["cache_type_k", "ctx_size", "port", "threads"],
        "added_in_b": ["no_mmproj"],
        "removed_in_b": ["verbose"],
    }
    if not isinstance(data, dict):
        return False, "not a dict"
    norm = {k: sorted(v) if isinstance(v, list) else v for k, v in data.items()}
    if norm == expected:
        return True, "ok"
    return False, f"got {norm}, expected {expected}"


# ---------------- Определение 16 задач + эталоны для --self-test ----------------


@dataclass
class EvalTask:
    task_id: str
    category: str
    system_prompt: str
    user_prompt: str
    verifier: Callable[[str], tuple[bool, str]]
    reference_answer: str


TASKS: list[EvalTask] = [
    EvalTask(
        task_id="code_lru_cache",
        category="coding",
        system_prompt="You are an expert Python engineer. Output only valid Python code.",
        user_prompt=(
            "Implement a Python class `LRUCache` with O(1) operations:\n"
            "- `__init__(self, capacity: int)` (capacity >= 1)\n"
            "- `get(self, key: int) -> int`: return value if present (and mark as most recently used), else `-1`.\n"
            "- `put(self, key: int, value: int) -> None`: insert or update key (mark as most recently used); "
            "if size exceeds capacity, evict the least recently used key.\n"
            "Return only Python code."
        ),
        verifier=verify_lru_cache,
        reference_answer=(
            "from collections import OrderedDict\n"
            "class LRUCache:\n"
            "    def __init__(self, capacity: int):\n"
            "        self.cap = capacity\n"
            "        self.d = OrderedDict()\n"
            "    def get(self, key: int) -> int:\n"
            "        if key not in self.d: return -1\n"
            "        self.d.move_to_end(key)\n"
            "        return self.d[key]\n"
            "    def put(self, key: int, value: int) -> None:\n"
            "        if key in self.d: self.d.move_to_end(key)\n"
            "        self.d[key] = value\n"
            "        if len(self.d) > self.cap: self.d.popitem(last=False)\n"
        ),
    ),
    EvalTask(
        task_id="code_merge_intervals",
        category="coding",
        system_prompt="You are an expert Python engineer. Output only valid Python code.",
        user_prompt=(
            "Implement `merge_and_gaps(intervals: list[tuple[int, int]]) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]`.\n"
            "- Merge overlapping OR touching/adjacent intervals (e.g. `(1, 3)` and `(3, 5)` merge into `(1, 5)`).\n"
            "- Return `(merged, gaps)` sorted ascending, where `gaps` contains `(prev_end, next_start)` between consecutive merged intervals.\n"
            "- For empty input return `([], [])`; for a single merged interval return `([interval], [])`.\n"
            "Return only Python code."
        ),
        verifier=verify_merge_intervals,
        reference_answer=(
            "def merge_and_gaps(intervals):\n"
            "    if not intervals: return ([], [])\n"
            "    s = sorted(intervals)\n"
            "    merged = [s[0]]\n"
            "    for a, b in s[1:]:\n"
            "        la, lb = merged[-1]\n"
            "        if a <= lb: merged[-1] = (la, max(lb, b))\n"
            "        else: merged.append((a, b))\n"
            "    gaps = [(merged[i][1], merged[i+1][0]) for i in range(len(merged)-1)]\n"
            "    return (merged, gaps)\n"
        ),
    ),
    EvalTask(
        task_id="code_expr_eval",
        category="coding",
        system_prompt="You are an expert Python engineer. Output only valid Python code.",
        user_prompt=(
            "Implement `eval_expr(s: str) -> float` that evaluates arithmetic expressions containing "
            "`+`, `-`, `*`, `/`, parentheses `()`, spaces, integers/floats, and unary `-` (including `--4` or `-(1+2)`).\n"
            "Do NOT use `eval`, `exec`, `compile`, or `ast.literal_eval`. Return only Python code."
        ),
        verifier=verify_expr_eval,
        reference_answer=(
            "import re\n"
            "def eval_expr(s: str) -> float:\n"
            "    toks = re.findall(r'\\d+(?:\\.\\d+)?|[()+\\-*/]', s)\n"
            "    pos = 0\n"
            "    def parse_expr():\n"
            "        nonlocal pos\n"
            "        v = parse_term()\n"
            "        while pos < len(toks) and toks[pos] in ('+', '-'):\n"
            "            op = toks[pos]; pos += 1\n"
            "            r = parse_term()\n"
            "            v = v + r if op == '+' else v - r\n"
            "        return v\n"
            "    def parse_term():\n"
            "        nonlocal pos\n"
            "        v = parse_unary()\n"
            "        while pos < len(toks) and toks[pos] in ('*', '/'):\n"
            "            op = toks[pos]; pos += 1\n"
            "            r = parse_unary()\n"
            "            v = v * r if op == '*' else v / r\n"
            "        return v\n"
            "    def parse_unary():\n"
            "        nonlocal pos\n"
            "        if toks[pos] == '-': pos += 1; return -parse_unary()\n"
            "        if toks[pos] == '+': pos += 1; return parse_unary()\n"
            "        if toks[pos] == '(': pos += 1; v = parse_expr(); pos += 1; return v\n"
            "        v = float(toks[pos]); pos += 1; return v\n"
            "    return float(parse_expr())\n"
        ),
    ),
    EvalTask(
        task_id="code_topo_sort",
        category="coding",
        system_prompt="You are an expert Python engineer. Output only valid Python code.",
        user_prompt=(
            "Implement `lex_toposort(nodes: list[str], edges: list[tuple[str, str]]) -> list[str] | None`.\n"
            "- Each edge `(u, v)` means `u` must appear before `v`.\n"
            "- Ignore duplicate edges.\n"
            "- Return the lexicographically smallest valid topological ordering of all `nodes`, or `None` if there is a cycle.\n"
            "Return only Python code."
        ),
        verifier=verify_topo_sort,
        reference_answer=(
            "import heapq\n"
            "def lex_toposort(nodes, edges):\n"
            "    adj = {n: set() for n in nodes}\n"
            "    indeg = {n: 0 for n in nodes}\n"
            "    for u, v in set(edges):\n"
            "        adj[u].add(v)\n"
            "        indeg[v] += 1\n"
            "    h = [n for n in nodes if indeg[n] == 0]\n"
            "    heapq.heapify(h)\n"
            "    res = []\n"
            "    while h:\n"
            "        u = heapq.heappop(h)\n"
            "        res.append(u)\n"
            "        for v in adj[u]:\n"
            "            indeg[v] -= 1\n"
            "            if indeg[v] == 0: heapq.heappush(h, v)\n"
            "    return res if len(res) == len(nodes) else None\n"
        ),
    ),
    EvalTask(
        task_id="code_bugfix_billing",
        category="coding",
        system_prompt="You are an expert Python engineer. Output only valid Python code.",
        user_prompt=(
            "Fix all bugs in the Python function below according to the specification:\n"
            "Specification for `calculate_total_cents(items, coupons=None) -> int`:\n"
            "1. Do NOT mutate `items`, `coupons`, or any dict inside them, and avoid mutable default arguments.\n"
            "2. Compute subtotal = sum(item['price_cents'] * item['qty']).\n"
            "3. Apply all `'fixed'` coupons first (subtracting their `'value'` in cents), clamping at `0`.\n"
            "4. Then apply all `'percent'` coupons sequentially (each reduces remaining amount by `value`%), "
            "rounding the final amount to the nearest integer cent using `ROUND_HALF_UP` (exact Decimal math).\n\n"
            "Buggy code:\n"
            "```python\n"
            "def calculate_total_cents(items, coupons=[]):\n"
            "    total = 0\n"
            "    for it in items:\n"
            "        it['subtotal'] = it['price_cents'] * it['qty']\n"
            "        total += it['subtotal']\n"
            "    for c in coupons:\n"
            "        if c['type'] == 'percent':\n"
            "            total = total * (1 - c['value'] / 100)\n"
            "        elif c['type'] == 'fixed':\n"
            "            total -= c['value']\n"
            "    return int(total)\n"
            "```\n"
            "Return only the corrected Python code."
        ),
        verifier=verify_bugfix_billing,
        reference_answer=(
            "from decimal import Decimal, ROUND_HALF_UP\n"
            "def calculate_total_cents(items, coupons=None) -> int:\n"
            "    coupons = [] if coupons is None else list(coupons)\n"
            "    total = Decimal(sum(it['price_cents'] * it['qty'] for it in items))\n"
            "    for c in coupons:\n"
            "        if c['type'] == 'fixed':\n"
            "            total -= Decimal(c['value'])\n"
            "    if total < 0: total = Decimal(0)\n"
            "    for c in coupons:\n"
            "        if c['type'] == 'percent':\n"
            "            total = total * (Decimal(100) - Decimal(c['value'])) / Decimal(100)\n"
            "    return int(total.quantize(Decimal('1'), rounding=ROUND_HALF_UP))\n"
        ),
    ),
    EvalTask(
        task_id="code_sql_analytics",
        category="coding",
        system_prompt="You are an expert SQLite engineer. Return only a single SQLite SELECT/WITH query.",
        user_prompt=(
            "Given SQLite tables:\n"
            "- `customers(id INTEGER, name TEXT, tier TEXT)`\n"
            "- `orders(id INTEGER, customer_id INTEGER, region TEXT, amount INTEGER, created_at TEXT)` (ISO dates `'YYYY-MM-DD'`)\n\n"
            "Write a single SQLite query that finds, for each `region`, the top customer by total `amount` "
            "across orders placed in year `'2026'` by customers with `tier = 'pro'`.\n"
            "- Break ties by `customers.name ASC`.\n"
            "- Return columns: `(region, customer_name, total_amount)` ordered by `region ASC`.\n"
            "Output only the SQL query."
        ),
        verifier=verify_sql_analytics,
        reference_answer=(
            "WITH agg AS (\n"
            "  SELECT o.region, c.name AS customer_name, SUM(o.amount) AS total_amount\n"
            "  FROM orders o JOIN customers c ON c.id = o.customer_id\n"
            "  WHERE c.tier = 'pro' AND o.created_at >= '2026-01-01' AND o.created_at < '2027-01-01'\n"
            "  GROUP BY o.region, c.id, c.name\n"
            "), ranked AS (\n"
            "  SELECT region, customer_name, total_amount,\n"
            "         ROW_NUMBER() OVER (PARTITION BY region ORDER BY total_amount DESC, customer_name ASC) AS rn\n"
            "  FROM agg\n"
            ")\n"
            "SELECT region, customer_name, total_amount FROM ranked WHERE rn = 1 ORDER BY region ASC;"
        ),
    ),
    EvalTask(
        task_id="ifeval_strict_json",
        category="ifeval",
        system_prompt="Follow formatting constraints strictly. Output raw JSON only.",
        user_prompt=(
            "Return ONLY a raw valid JSON array of exactly 3 server objects (NO markdown fences, NO prose before or after).\n"
            "Constraints:\n"
            "1. Each object must have ONLY these exact 4 keys: `name` (non-empty string), `cores` (integer), `ram_gb` (integer), `tags` (array of exactly 2 strings).\n"
            "2. The sum of `ram_gb` across all 3 servers must equal `192`.\n"
            "3. `cores` must be strictly ascending across the 3 objects (`s0.cores < s1.cores < s2.cores`)."
        ),
        verifier=verify_ifeval_strict_json,
        reference_answer=(
            '[{"name":"node-a","cores":8,"ram_gb":32,"tags":["cpu","edge"]},'
            '{"name":"node-b","cores":16,"ram_gb":64,"tags":["gpu","dev"]},'
            '{"name":"node-c","cores":32,"ram_gb":96,"tags":["gpu","prod"]}]'
        ),
    ),
    EvalTask(
        task_id="ifeval_russian_constraints",
        category="ifeval",
        system_prompt="Ты технический редактор. Строго соблюдай все ограничения формата.",
        user_prompt=(
            "Напиши короткую техническую заметку на русском языке о квантизации KV-кэша при локальном запуске LLM, "
            "строго выполнив ВСЕ 5 условий:\n"
            "1. Ответ состоит ровно из 5 непустых строк: первые 4 строки — маркированный список (каждая начинается с `- `), "
            "а 5-я строка начинается точно с `Итог:` (без дефиса).\n"
            "2. Общая длина текста — строго от 50 до 85 слов.\n"
            "3. В тексте обязательно должна встретиться точная фраза `Flash Attention`.\n"
            "4. В тексте НЕЛЬЗЯ использовать слова с корнями «облако»/«облачный» и «телеметрия».\n"
            "5. Не добавляй заголовков и лишних комментариев до или после 5 строк."
        ),
        verifier=verify_ifeval_russian,
        reference_answer=(
            "- Квантизация KV-кэша в формат q8_0 почти вдвое уменьшает расход памяти на длинном контексте.\n"
            "- Совместное включение Flash Attention снижает пиковую нагрузку на память GPU при обработке длинных промптов.\n"
            "- Чтение сжатых ключей и значений ускоряет генерацию токенов за счёт меньшей нагрузки на шину памяти.\n"
            "- При контексте 32K точность извлечения фактов остаётся стабильной без заметной деградации качества ответов.\n"
            "Итог: связка q8_0 и Flash Attention является практичным выбором по умолчанию для локальных моделей на Apple Silicon."
        ),
    ),
    EvalTask(
        task_id="ifeval_csv_transform",
        category="ifeval",
        system_prompt="Follow formatting constraints strictly. Output raw CSV only.",
        user_prompt=(
            "Convert the order notes below into RAW CSV ONLY (no markdown fences, no commentary).\n"
            "Header must be: `sku,qty,unit_price,total`\n"
            "Compute integer `total = qty * unit_price` and sort rows by `total` descending.\n\n"
            "Notes:\n"
            "- Item SSD-01: 5 units at 210 each.\n"
            "- Item FAN-03: 6 units at 40 each.\n"
            "- Item GPU-02: 2 units at 1200 each.\n"
            "- Item RAM-04: 4 units at 450 each."
        ),
        verifier=verify_ifeval_csv,
        reference_answer="sku,qty,unit_price,total\nGPU-02,2,1200,2400\nRAM-04,4,450,1800\nSSD-01,5,210,1050\nFAN-03,6,40,240",
    ),
    EvalTask(
        task_id="ifeval_tool_call",
        category="ifeval",
        system_prompt="You are a function-calling router. Output only a valid JSON object.",
        user_prompt=(
            "Available tools:\n"
            "1. `search_logs(service: str, level: str, last_minutes: int)`\n"
            "2. `restart_service(service: str, graceful: bool)`\n"
            "3. `query_metrics(service: str, metric: str, window_minutes: int, step_seconds: int)` "
            "(allowed metrics: `rps`, `error_rate`, `latency_p50`, `latency_p95`, `latency_p99`)\n\n"
            "User request: «Посмотри 95-й перцентиль задержки сервиса auth-api за последние 30 минут с шагом 1 минута».\n"
            "Return ONLY a JSON object with exact schema: `{\"tool\": \"...\", \"arguments\": {...}}`."
        ),
        verifier=verify_ifeval_tool_call,
        reference_answer='{"tool": "query_metrics", "arguments": {"service": "auth-api", "metric": "latency_p95", "window_minutes": 30, "step_seconds": 60}}',
    ),
    EvalTask(
        task_id="math_combinatorics",
        category="math_logic",
        system_prompt="Solve carefully and end your response with `FINAL: <integer>`.",
        user_prompt=(
            "How many 4-digit integers from 1000 to 9999 inclusive are divisible by 7 AND have the sum of their decimal digits equal to 14?\n"
            "End your response with a line of the exact form `FINAL: <integer>`."
        ),
        verifier=verify_math_combinatorics,
        reference_answer=f"FINAL: {sum(1 for n in range(1000, 10000) if n % 7 == 0 and sum(int(d) for d in str(n)) == 14)}",
    ),
    EvalTask(
        task_id="math_bayes",
        category="math_logic",
        system_prompt="Solve carefully and end your response with `FINAL: a/b` (reduced fraction).",
        user_prompt=(
            "A hardware diagnostic detects a faulty GPU memory chip with 96% sensitivity (true positive rate) "
            "and a 5% false positive rate on healthy chips. If exactly 2% of chips are faulty, "
            "what is the exact probability that a chip testing positive is truly faulty?\n"
            "Express the exact answer as a reduced fraction `a/b` on the final line: `FINAL: a/b`."
        ),
        verifier=verify_math_bayes,
        reference_answer="FINAL: 96/341",
    ),
    EvalTask(
        task_id="logic_constraints",
        category="math_logic",
        system_prompt="Solve the logic puzzle and output only the final JSON object.",
        user_prompt=(
            "Четыре инженера (Алиса, Борис, Вера, Глеб) используют четыре разных движка (`llama.cpp`, `MLX`, `Strata`, `vLLM`) "
            "и четыре разных кванта (`Q4`, `Q5`, `Q6`, `Q8`). Известно:\n"
            "1. Пользователь `MLX` работает с `Q4`, и это не Глеб и не Вера.\n"
            "2. Борис использует `llama.cpp`, но не `Q5` и не `Q6`.\n"
            "3. Вера использует `Strata`, и её квант имеет больше бит, чем квант Глеба.\n"
            "4. Глеб не использует `Q6`.\n\n"
            "Определите единственное распределение и выведите ТОЛЬКО JSON-объект вида:\n"
            "`{\"Алиса\": {\"engine\": \"...\", \"quant\": \"...\"}, \"Борис\": ..., \"Вера\": ..., \"Глеб\": ...}`."
        ),
        verifier=verify_logic_constraints,
        reference_answer=(
            '{"Алиса": {"engine": "MLX", "quant": "Q4"}, '
            '"Борис": {"engine": "llama.cpp", "quant": "Q8"}, '
            '"Вера": {"engine": "Strata", "quant": "Q6"}, '
            '"Глеб": {"engine": "vLLM", "quant": "Q5"}}'
        ),
    ),
    EvalTask(
        task_id="logic_code_trace",
        category="math_logic",
        system_prompt="Trace the Python code carefully and end with `FINAL: [...]`.",
        user_prompt=(
            "What exact list does the following Python code print?\n"
            "```python\n"
            "funcs = [lambda x, i=k: x + i for k in range(3)]\n"
            "base = [f(10) for f in funcs]\n"
            "alias = base\n"
            "copy_list = base[:]\n"
            "base[0] = 99\n"
            "res = [x + 2 for x in copy_list] + [alias[0]]\n"
            "print(res)\n"
            "```\n"
            "End your response with the exact line: `FINAL: [...]`."
        ),
        verifier=verify_logic_code_trace,
        reference_answer="FINAL: [12, 13, 14, 99]",
    ),
    EvalTask(
        task_id="extract_ru_spec",
        category="extraction",
        system_prompt="Extract exact facts from the text and output only a JSON object.",
        user_prompt=(
            "Извлеки параметры целевого продакшн-контура из текста ниже (игнорируй старые/тестовые значения) "
            "и верни ТОЛЬКО JSON с ключами `host` (str), `port` (int), `ctx_size` (int), `kv_type` (str), `wired_limit_mb` (int):\n\n"
            "«Ранее локальный стенд крутился на 0.0.0.0:8080 с контекстом 16384 и KV-кэшем f16 при wired_limit_mb = 0. "
            "После аудита безопасности целевой продакшн-инстанс перевели строго на loopback 127.0.0.1 и порт 8089, "
            "увеличив рабочее окно контекста до 65536 токенов со сжатием KV-кэша q8_0. "
            "Для стабильности на 48 GB Unified Memory лимит iogpu.wired_limit_mb зафиксировали на 40960 (вместо чернового варианта 38000).»"
        ),
        verifier=verify_extract_ru_spec,
        reference_answer='{"host": "127.0.0.1", "port": 8089, "ctx_size": 65536, "kv_type": "q8_0", "wired_limit_mb": 40960}',
    ),
    EvalTask(
        task_id="extract_config_diff",
        category="extraction",
        system_prompt="Compare the two configs accurately and output only a JSON object.",
        user_prompt=(
            "Compare Config A and Config B below. Return ONLY a JSON object with exact keys:\n"
            "- `changed`: sorted list of keys present in both A and B with DIFFERENT values\n"
            "- `added_in_b`: sorted list of keys present in B but NOT in A\n"
            "- `removed_in_b`: sorted list of keys present in A but NOT in B\n\n"
            "Config A:\n"
            "host = 127.0.0.1\n"
            "port = 8080\n"
            "ctx_size = 16384\n"
            "flash_attn = on\n"
            "cache_type_k = f16\n"
            "cache_type_v = q8_0\n"
            "threads = 6\n"
            "parallel = 1\n"
            "offline = true\n"
            "verbose = true\n\n"
            "Config B:\n"
            "offline = true\n"
            "host = 127.0.0.1\n"
            "parallel = 1\n"
            "port = 8090\n"
            "threads = 8\n"
            "flash_attn = on\n"
            "cache_type_k = q8_0\n"
            "cache_type_v = q8_0\n"
            "ctx_size = 32768\n"
            "no_mmproj = true\n"
        ),
        verifier=verify_extract_config_diff,
        reference_answer='{"changed": ["cache_type_k", "ctx_size", "port", "threads"], "added_in_b": ["no_mmproj"], "removed_in_b": ["verbose"]}',
    ),
]


def run_self_test() -> int:
    # Также проверим единственность решения логической задачи
    import itertools

    engines = ["llama.cpp", "MLX", "Strata", "vLLM"]
    quants = ["Q4", "Q5", "Q6", "Q8"]
    bits = {"Q4": 4, "Q5": 5, "Q6": 6, "Q8": 8}
    people = ["Алиса", "Борис", "Вера", "Глеб"]
    sols = []
    for pe in itertools.permutations(engines):
        for pq in itertools.permutations(quants):
            m = {p: (e, q) for p, e, q in zip(people, pe, pq)}
            # 1. MLX -> Q4, not Gleb, not Vera
            mlx_p = [p for p, (e, _) in m.items() if e == "MLX"][0]
            if m[mlx_p][1] != "Q4" or mlx_p in ("Глеб", "Вера"):
                continue
            # 2. Boris -> llama.cpp, not Q5, not Q6
            if m["Борис"][0] != "llama.cpp" or m["Борис"][1] in ("Q5", "Q6"):
                continue
            # 3. Vera -> Strata, bits(Vera) > bits(Gleb)
            if m["Вера"][0] != "Strata" or not (bits[m["Вера"][1]] > bits[m["Глеб"][1]]):
                continue
            # 4. Gleb != Q6
            if m["Глеб"][1] == "Q6":
                continue
            sols.append(m)
    assert len(sols) == 1, f"Logic puzzle not unique! Solutions: {sols}"

    # Проверим trace-сниппет
    funcs = [lambda x, i=k: x + i for k in range(3)]
    base = [f(10) for f in funcs]
    alias = base
    copy_list = base[:]
    base[0] = 99
    res = [x + 2 for x in copy_list] + [alias[0]]
    assert res == [12, 13, 14, 99], f"Unexpected trace: {res}"

    failures = 0
    for t in TASKS:
        ok, detail = t.verifier(t.reference_answer)
        status = "PASS" if ok else "FAIL"
        print(f"[self-test] {t.task_id:28s} ({t.category:10s}): {status} ({detail})")
        if not ok:
            failures += 1
    print(f"[self-test] total={len(TASKS)} passed={len(TASKS)-failures} failed={failures}")
    return 0 if failures == 0 else 1


def render_markdown(report: dict[str, Any]) -> str:
    meta = report["meta"]
    lines = [
        f"# Quality Eval Summary — {meta['engine_label']}",
        "",
        f"- **Date:** `{meta['started_at']}`",
        f"- **Endpoint:** `{meta['base_url']}`",
        f"- **Model:** `{meta['model']}`",
        f"- **Params:** `max_tokens={meta['max_tokens']}`, `temperature={meta['temperature']}`, `disable_thinking={meta['disable_thinking']}`",
        f"- **Overall Score:** **{report['overall']['passed']} / {report['overall']['total']} ({report['overall']['pct']:.1f}%)**",
        "",
        "## По категориям",
        "",
        "| Категория | Пройдено | Всего | Точность |",
        "| --- | ---: | ---: | ---: |",
    ]
    for cat, st in report["by_category"].items():
        lines.append(f"| `{cat}` | {st['passed']} | {st['total']} | {st['pct']:.1f}% |")
    lines += [
        "",
        "## По задачам",
        "",
        "| Задача | Категория | Статус | Детали | Время (с) | Токены (out) | Finish |",
        "| --- | --- | :---: | --- | ---: | ---: | --- |",
    ]
    for r in report["runs"]:
        st = "PASS" if r["passed"] else "FAIL"
        lines.append(
            f"| `{r['task_id']}` | `{r['category']}` | **{st}** | {r['detail']} | "
            f"{r['elapsed_ms']/1000:.2f} | {r['completion_tokens'] or '—'} | `{r['finish_reason']}` |"
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Offline 16-task quality eval suite (127.0.0.1 only).")
    parser.add_argument("--self-test", action="store_true", help="Verify all 16 reference answers and graders locally")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--model", default="")
    parser.add_argument("--engine-label", default="local-server")
    parser.add_argument("--max-tokens", type=int, default=3072)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--disable-thinking", action="store_true")
    parser.add_argument("--out-dir", default="")
    args = parser.parse_args()

    if args.self_test:
        return run_self_test()

    parsed_url = ensure_loopback(args.base_url)
    model = args.model or detect_model(args.base_url)
    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    started_at = dt.datetime.now().astimezone().isoformat(timespec="seconds")
    print(f"[eval] endpoint={args.base_url} model={model} tasks={len(TASKS)} max_tokens={args.max_tokens}", flush=True)

    runs: list[dict[str, Any]] = []
    jsonl_fh = (out_dir / "eval-runs.jsonl").open("w", encoding="utf-8") if out_dir else None
    try:
        for idx, task in enumerate(TASKS, 1):
            resp = call_chat_completion(
                parsed_url=parsed_url,
                model=model,
                system_prompt=task.system_prompt,
                user_prompt=task.user_prompt,
                max_tokens=args.max_tokens,
                temperature=args.temperature,
                disable_thinking=args.disable_thinking,
            )
            ok, detail = task.verifier(resp["content"])
            rec = {
                "task_id": task.task_id,
                "category": task.category,
                "passed": ok,
                "detail": detail,
                "elapsed_ms": resp["elapsed_ms"],
                "prompt_tokens": resp["prompt_tokens"],
                "completion_tokens": resp["completion_tokens"],
                "finish_reason": resp["finish_reason"],
                "reasoning_chars": len(resp["reasoning"]),
                "content": resp["content"],
                "reasoning_preview": resp["reasoning"][:240],
            }
            runs.append(rec)
            if jsonl_fh:
                jsonl_fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                jsonl_fh.flush()
            print(
                f"[{idx:02d}/{len(TASKS)}] {task.task_id:28s} | {'PASS' if ok else 'FAIL'} | "
                f"{resp['elapsed_ms']/1000:5.2f}s | out_tok={str(resp['completion_tokens']):>4s} | "
                f"finish={resp['finish_reason']} | {detail}",
                flush=True,
            )
    finally:
        if jsonl_fh:
            jsonl_fh.close()

    by_cat: dict[str, dict[str, Any]] = {}
    for r in runs:
        c = by_cat.setdefault(r["category"], {"passed": 0, "total": 0})
        c["total"] += 1
        if r["passed"]:
            c["passed"] += 1
    for c in by_cat.values():
        c["pct"] = round(100.0 * c["passed"] / c["total"], 1)

    total_pass = sum(1 for r in runs if r["passed"])
    report = {
        "meta": {
            "started_at": started_at,
            "finished_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
            "engine_label": args.engine_label,
            "base_url": args.base_url,
            "model": model,
            "max_tokens": args.max_tokens,
            "temperature": args.temperature,
            "disable_thinking": args.disable_thinking,
        },
        "overall": {
            "passed": total_pass,
            "total": len(runs),
            "pct": round(100.0 * total_pass / len(runs), 1),
        },
        "by_category": by_cat,
        "runs": runs,
    }

    md = render_markdown(report)
    print("\n" + md, flush=True)
    if out_dir:
        (out_dir / "eval-results.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (out_dir / "eval-summary.md").write_text(md, encoding="utf-8")
        print(f"[eval] artifacts saved to: {out_dir}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
