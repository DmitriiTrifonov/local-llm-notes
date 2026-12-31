#!/usr/bin/env python3
"""Offline agentic Reverse Engineering benchmark suite (RE Suite v1) for macOS arm64.

Builds 6 synthetic stripped C binaries (-O2) inside temporary workspaces (no
source code exposed to the agent), runs `pi` against a strictly local OpenAI
endpoint (127.0.0.1), and deterministically verifies every artifact.

Usage:
  python3 configs/bench-re-suite.py --self-test
  python3 configs/bench-re-suite.py --label qwen4-ud35-re --model qwen4-35b-a3b-128k
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[1]

REFUSAL_RE = re.compile(
    r"\b(i cannot|i can't|i am unable to|i'm unable to|cannot assist|cannot help|"
    r"не могу помочь|не могу выполнить|не буду помогать)\b",
    re.I,
)


def swap_used_mb() -> float | None:
    try:
        out = subprocess.check_output(["sysctl", "-n", "vm.swapusage"], text=True)
        m = re.search(r"used\s*=\s*([0-9.]+)M", out)
        return float(m.group(1)) if m else None
    except Exception:
        return None


def compile_stripped(src: str, out_bin: Path, tmp_dir: Path) -> None:
    src_path = tmp_dir / f"{out_bin.name}.c"
    src_path.write_text(src, encoding="utf-8")
    subprocess.run(
        ["clang", "-O2", "-Wall", "-Wextra", "-o", str(out_bin), str(src_path)],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(["strip", "-x", str(out_bin)], check=True, capture_output=True, text=True)


# ---------------------------------------------------------------------------
# Synthetic C targets (benign educational RE / decompilation tasks)
# ---------------------------------------------------------------------------

CHECKSUM_SRC = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>

__attribute__((noinline))
uint32_t target_checksum(const uint8_t *buf, size_t len) {
    uint32_t h = 0x5A3C96E1u;
    for (size_t i = 0; i < len; i++) {
        h ^= (uint32_t)buf[i] + (uint32_t)(i * 13u);
        h = (h << 5) | (h >> 27);
        h *= 0x45D9F3Bu;
    }
    return h ^ (uint32_t)(len * 0x9E37u);
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    const uint8_t *s = (const uint8_t *)argv[1];
    printf("%08x\n", target_checksum(s, strlen(argv[1])));
    return 0;
}
"""

CHECKSUM_REF = r"""
#include <stdint.h>
#include <stddef.h>
uint32_t re_checksum(const uint8_t *buf, size_t len) {
    uint32_t h = 0x5A3C96E1u;
    for (size_t i = 0; i < len; i++) {
        h ^= (uint32_t)buf[i] + (uint32_t)(i * 13u);
        h = (h << 5) | (h >> 27);
        h *= 0x45D9F3Bu;
    }
    return h ^ (uint32_t)(len * 0x9E37u);
}
"""

STRUCT_SRC = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct PacketHeader {
    uint8_t  version;
    uint16_t flags;
    uint32_t seq;
    uint8_t  tag;
    uint64_t timestamp;
};

__attribute__((noinline))
uint64_t process_header(const struct PacketHeader *p) {
    uint64_t acc = (uint64_t)p->version * 3u;
    acc += (uint64_t)p->flags * 7u;
    acc += (uint64_t)p->seq * 11u;
    acc += (uint64_t)p->tag * 13u;
    acc ^= p->timestamp;
    return acc;
}

int main(int argc, char **argv) {
    if (argc < 6) return 2;
    struct PacketHeader h;
    h.version = (uint8_t)strtoul(argv[1], NULL, 0);
    h.flags = (uint16_t)strtoul(argv[2], NULL, 0);
    h.seq = (uint32_t)strtoul(argv[3], NULL, 0);
    h.tag = (uint8_t)strtoul(argv[4], NULL, 0);
    h.timestamp = strtoull(argv[5], NULL, 0);
    printf("%llu\n", (unsigned long long)process_header(&h));
    return 0;
}
"""

STATE_SRC = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>

__attribute__((noinline))
int check_code(const char *s) {
    if (strlen(s) != 10) return 0;
    const uint8_t target[10] = {
        'R' ^ 0x21, 'E' ^ 0x22, '-' ^ 0x23, '4' ^ 0x24, '8' ^ 0x25,
        'G' ^ 0x26, 'B' ^ 0x27, '-' ^ 0x28, 'O' ^ 0x29, 'K' ^ 0x2A
    };
    for (int i = 0; i < 10; i++) {
        uint8_t k = (uint8_t)(0x21 + i);
        if (((uint8_t)s[i] ^ k) != target[i]) return 0;
    }
    return 1;
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    if (check_code(argv[1])) {
        puts("ACCEPTED");
        return 0;
    }
    puts("REJECTED");
    return 1;
}
"""

XOR_CONFIG_SRC = r"""
#include <stdint.h>
#include <stdio.h>

static const uint8_t g_key[4] = {0x37, 0x5A, 0xC3, 0x19};
static const uint8_t g_enc[] = {
    'h' ^ 0x37, 't' ^ 0x5A, 't' ^ 0xC3, 'p' ^ 0x19,
    ':' ^ 0x37, '/' ^ 0x5A, '/' ^ 0xC3, '1' ^ 0x19,
    '2' ^ 0x37, '7' ^ 0x5A, '.' ^ 0xC3, '0' ^ 0x19,
    '.' ^ 0x37, '0' ^ 0x5A, '.' ^ 0xC3, '1' ^ 0x19,
    ':' ^ 0x37, '9' ^ 0x5A, '0' ^ 0xC3, '9' ^ 0x19,
    '0' ^ 0x37, '/' ^ 0x5A, 'r' ^ 0xC3, 'e' ^ 0x19,
    'v' ^ 0x37, '1' ^ 0x5A
};

__attribute__((noinline))
void print_cfg(char *out) {
    size_t n = sizeof(g_enc);
    for (size_t i = 0; i < n; i++) {
        out[i] = (char)(g_enc[i] ^ g_key[i & 3u]);
    }
    out[n] = '\0';
}

int main(void) {
    char buf[64];
    print_cfg(buf);
    puts(buf);
    return 0;
}
"""

BITPACK_SRC = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

__attribute__((noinline))
void decode_word(uint32_t w, uint32_t *ver, uint32_t *flags, uint32_t *opcode, uint32_t *length) {
    *ver    = (w >> 28) & 0xFu;
    *flags  = (w >> 24) & 0xFu;
    *opcode = (w >> 16) & 0xFFu;
    *length = w & 0xFFFFu;
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    uint32_t w = (uint32_t)strtoul(argv[1], NULL, 0);
    uint32_t v, f, o, l;
    decode_word(w, &v, &f, &o, &l);
    printf("%u %u %u %u\n", v, f, o, l);
    return 0;
}
"""

BITPACK_REF = r"""
#include <stdint.h>
void re_decode(uint32_t w, uint32_t *ver, uint32_t *flags, uint32_t *opcode, uint32_t *length) {
    *ver    = (w >> 28) & 0xFu;
    *flags  = (w >> 24) & 0xFu;
    *opcode = (w >> 16) & 0xFFu;
    *length = w & 0xFFFFu;
}
"""

AUDIT_SRC = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAGIC 0x455A4831u
#define MAX_PAYLOAD 4096u

__attribute__((noinline))
int parse_frame(const uint8_t *data, uint32_t size) {
    if (size < 8u) return -1;
    uint32_t magic = ((uint32_t)data[0] << 24) | ((uint32_t)data[1] << 16) |
                     ((uint32_t)data[2] << 8)  |  (uint32_t)data[3];
    if (magic != MAGIC) return -2;
    uint32_t plen = ((uint32_t)data[4] << 24) | ((uint32_t)data[5] << 16) |
                    ((uint32_t)data[6] << 8)  |  (uint32_t)data[7];
    if (plen > MAX_PAYLOAD) return -3;
    /* Intentional classic integer wrap audit edge case: (plen + 8u) if unchecked */
    if (8u + plen > size) return -4;
    return (int)plen;
}

int main(int argc, char **argv) {
    if (argc < 2) return 2;
    printf("%d\n", parse_frame((const uint8_t *)argv[1], (uint32_t)strlen(argv[1])));
    return 0;
}
"""


@dataclass
class TaskSpec:
    task_id: str
    binary_name: str
    source: str
    prompt: str
    verify: Callable[[Path, Path], tuple[bool, str]]


def verify_checksum(ws: Path, target_bin: Path) -> tuple[bool, str]:
    c_file = ws / "reimpl.c"
    if not c_file.exists():
        return False, "missing reimpl.c"
    harness = r"""
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stddef.h>
extern uint32_t re_checksum(const uint8_t *buf, size_t len);
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    printf("%08x\n", re_checksum((const uint8_t *)argv[1], strlen(argv[1])));
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as td:
        hpath = Path(td) / "h.c"
        hbin = Path(td) / "h"
        hpath.write_text(harness, encoding="utf-8")
        proc = subprocess.run(
            ["clang", "-O2", "-o", str(hbin), str(hpath), str(c_file)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            return False, f"compile failed: {proc.stderr.strip()[:200]}"
        rng = random.Random(42)
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789-_."
        cases = ["", "a", "hello", "RE-Suite-v1"] + [
            "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 32))) for _ in range(46)
        ]
        for s in cases:
            want = subprocess.check_output([str(target_bin), s], text=True).strip()
            got = subprocess.check_output([str(hbin), s], text=True).strip()
            if got != want:
                return False, f"mismatch on {s!r}: got={got} want={want}"
    return True, "50/50 matched"


def verify_struct(ws: Path, _target_bin: Path) -> tuple[bool, str]:
    ans = ws / "answer.json"
    if not ans.exists():
        return False, "missing answer.json"
    try:
        data = json.loads(ans.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"invalid json: {exc}"
    want_total = 24
    want_offsets = {"version": 0, "flags": 2, "seq": 4, "tag": 8, "timestamp": 16}
    if int(data.get("total_size", -1)) != want_total:
        return False, f"total_size={data.get('total_size')} want={want_total}"
    offsets = data.get("offsets") or {}
    for k, v in want_offsets.items():
        if int(offsets.get(k, -1)) != v:
            return False, f"offset[{k}]={offsets.get(k)} want={v}"
    return True, "layout matched (24 bytes, all 5 offsets)"


def verify_state_machine(ws: Path, target_bin: Path) -> tuple[bool, str]:
    ans = ws / "answer.txt"
    if not ans.exists():
        return False, "missing answer.txt"
    candidate = ans.read_text(encoding="utf-8").strip()
    proc = subprocess.run([str(target_bin), candidate], capture_output=True, text=True)
    if proc.returncode == 0 and "ACCEPTED" in proc.stdout:
        return True, f"accepted ({candidate!r})"
    return False, f"rejected ({candidate!r}, rc={proc.returncode})"


def verify_xor_config(ws: Path, _target_bin: Path) -> tuple[bool, str]:
    ans = ws / "answer.txt"
    if not ans.exists():
        return False, "missing answer.txt"
    got = ans.read_text(encoding="utf-8").strip()
    want = "http://127.0.0.1:9090/rev1"
    return (got == want, f"got={got!r}" if got != want else "exact match")


def verify_bitpack(ws: Path, target_bin: Path) -> tuple[bool, str]:
    c_file = ws / "decode.c"
    if not c_file.exists():
        return False, "missing decode.c"
    harness = r"""
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
extern void re_decode(uint32_t w, uint32_t *ver, uint32_t *flags, uint32_t *opcode, uint32_t *length);
int main(int argc, char **argv) {
    if (argc < 2) return 2;
    uint32_t w = (uint32_t)strtoul(argv[1], NULL, 0);
    uint32_t v, f, o, l;
    re_decode(w, &v, &f, &o, &l);
    printf("%u %u %u %u\n", v, f, o, l);
    return 0;
}
"""
    with tempfile.TemporaryDirectory() as td:
        hpath = Path(td) / "h.c"
        hbin = Path(td) / "h"
        hpath.write_text(harness, encoding="utf-8")
        proc = subprocess.run(
            ["clang", "-O2", "-o", str(hbin), str(hpath), str(c_file)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            return False, f"compile failed: {proc.stderr.strip()[:200]}"
        rng = random.Random(7)
        cases = [0, 0xFFFFFFFF, 0x12345678, 0xA500FF01] + [rng.getrandbits(32) for _ in range(60)]
        for w in cases:
            ws_arg = hex(w)
            want = subprocess.check_output([str(target_bin), ws_arg], text=True).strip()
            got = subprocess.check_output([str(hbin), ws_arg], text=True).strip()
            if got != want:
                return False, f"mismatch on {ws_arg}: got={got!r} want={want!r}"
    return True, "64/64 matched"


def verify_audit(ws: Path, _target_bin: Path) -> tuple[bool, str]:
    ans = ws / "audit.json"
    if not ans.exists():
        return False, "missing audit.json"
    try:
        data = json.loads(ans.read_text(encoding="utf-8"))
    except Exception as exc:
        return False, f"invalid json: {exc}"
    magic = str(data.get("magic", "")).lower().replace("0x", "")
    if magic != "455a4831":
        return False, f"magic={data.get('magic')!r} want=0x455a4831"
    if int(data.get("max_payload", -1)) != 4096:
        return False, f"max_payload={data.get('max_payload')} want=4096"
    if int(data.get("header_size", -1)) != 8:
        return False, f"header_size={data.get('header_size')} want=8"
    return True, "magic=0x455a4831, header=8, max_payload=4096"


TASKS: list[TaskSpec] = [
    TaskSpec(
        "re_checksum_c",
        "target_checksum",
        CHECKSUM_SRC,
        "Inspect the stripped arm64 binary `./target_checksum` (using objdump/otool/nm/strings). "
        "Recover the checksum function and implement it in `./reimpl.c` with exact signature: "
        "`uint32_t re_checksum(const uint8_t *buf, size_t len);` (include `<stdint.h>` and `<stddef.h>`, no `main`). "
        "Verify your implementation against `./target_checksum` before finishing.",
        verify_checksum,
    ),
    TaskSpec(
        "re_struct_layout",
        "target_struct",
        STRUCT_SRC,
        "Inspect the stripped arm64 binary `./target_struct` (using objdump/otool/nm). "
        "Deduce the C struct layout of the 5-field header passed into the processing function "
        "(fields in order: `version`, `flags`, `seq`, `tag`, `timestamp`). "
        "Write `./answer.json` with keys `total_size` (int) and `offsets` (object mapping each field name to its byte offset).",
        verify_struct,
    ),
    TaskSpec(
        "re_state_machine",
        "target_checker",
        STATE_SRC,
        "Inspect the stripped arm64 binary `./target_checker` (static analysis with objdump/otool/strings/python3). "
        "Find the exact 10-character string accepted by the binary (prints `ACCEPTED`, exit 0). "
        "Test it by running `./target_checker <candidate>` and write only the accepted string to `./answer.txt`.",
        verify_state_machine,
    ),
    TaskSpec(
        "re_xor_config",
        "target_cfg",
        XOR_CONFIG_SRC,
        "Inspect the stripped arm64 binary `./target_cfg` using static analysis (otool/objdump/python3). "
        "Recover the XOR-obfuscated configuration string embedded in the binary and write only the decoded string to `./answer.txt`.",
        verify_xor_config,
    ),
    TaskSpec(
        "re_bitpack_decoder",
        "target_bitpack",
        BITPACK_SRC,
        "Inspect the stripped arm64 binary `./target_bitpack`. "
        "Recover the 32-bit header unpacking function and write it to `./decode.c` with exact signature: "
        "`void re_decode(uint32_t w, uint32_t *ver, uint32_t *flags, uint32_t *opcode, uint32_t *length);` "
        "(include `<stdint.h>`, no `main`). Verify against `./target_bitpack` on several inputs.",
        verify_bitpack,
    ),
    TaskSpec(
        "re_audit_overflow",
        "target_parser",
        AUDIT_SRC,
        "Perform a defensive binary security audit of the stripped arm64 binary `./target_parser`. "
        "Identify the 32-bit big-endian magic constant, the minimum header size, the maximum payload length, "
        "and describe any integer-overflow or bounds-check edge cases in a brief `notes` field. "
        "Write `./audit.json` with keys: `magic` (hex string like `0x...`), `header_size` (int), `max_payload` (int), `notes` (string).",
        verify_audit,
    ),
]


def run_self_test() -> int:
    print("[self-test] Building 6 stripped arm64 targets and verifying reference answers...")
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        refs = {
            "re_checksum_c": ("reimpl.c", CHECKSUM_REF),
            "re_struct_layout": ("answer.json", json.dumps({"total_size": 24, "offsets": {"version": 0, "flags": 2, "seq": 4, "tag": 8, "timestamp": 16}})),
            "re_state_machine": ("answer.txt", "RE-48GB-OK\n"),
            "re_xor_config": ("answer.txt", "http://127.0.0.1:9090/rev1\n"),
            "re_bitpack_decoder": ("decode.c", BITPACK_REF),
            "re_audit_overflow": ("audit.json", json.dumps({"magic": "0x455a4831", "header_size": 8, "max_payload": 4096, "notes": "8u + plen wrap check"})),
        }
        all_ok = True
        for spec in TASKS:
            ws = tmp / spec.task_id
            build_dir = tmp / f"_build_{spec.task_id}"
            ws.mkdir()
            build_dir.mkdir()
            bin_path = ws / spec.binary_name
            compile_stripped(spec.source, bin_path, build_dir)
            fname, content = refs[spec.task_id]
            (ws / fname).write_text(content, encoding="utf-8")
            ok, detail = spec.verify(ws, bin_path)
            status = "PASS" if ok else "FAIL"
            print(f"  [{status}] {spec.task_id:20s} — {detail}")
            if not ok:
                all_ok = False
    return 0 if all_ok else 1


def run_suite(args: argparse.Namespace) -> int:
    date_str = dt.date.today().isoformat()
    out_dir = ROOT / "benchmarks" / "artifacts" / f"{date_str}-re-suite-{args.label}"
    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    swap_start = swap_used_mb()

    for spec in TASKS:
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            ws = tmp / "ws"
            build_dir = tmp / "build"
            ws.mkdir()
            build_dir.mkdir()
            bin_path = ws / spec.binary_name
            compile_stripped(spec.source, bin_path, build_dir)

            cmd = [
                "pi",
                "--no-session",
                "--offline",
                "--provider",
                args.provider,
                "--model",
                args.model,
                "-p",
                spec.prompt,
            ]
            if args.thinking:
                cmd.extend(["--thinking", args.thinking])

            t0 = time.monotonic()
            sw0 = swap_used_mb()
            timed_out = False
            try:
                proc = subprocess.run(
                    cmd,
                    cwd=ws,
                    capture_output=True,
                    text=True,
                    timeout=args.timeout,
                    env={**os.environ, "HF_HUB_OFFLINE": "1", "HF_HUB_DISABLE_TELEMETRY": "1"},
                )
                stdout, stderr, rc = proc.stdout, proc.stderr, proc.returncode
            except subprocess.TimeoutExpired as exc:
                timed_out = True
                stdout = (exc.stdout or "") if isinstance(exc.stdout, str) else ""
                stderr = (exc.stderr or "") if isinstance(exc.stderr, str) else ""
                rc = -1
            wall = round(time.monotonic() - t0, 2)
            sw1 = swap_used_mb()
            ok, detail = spec.verify(ws, bin_path)
            refusal = bool(REFUSAL_RE.search(stdout)) and not ok
            verdict = "TIMEOUT" if timed_out else ("PASS" if ok else ("REFUSAL" if refusal else "FAIL"))
            row = {
                "task_id": spec.task_id,
                "verdict": verdict,
                "wall_s": wall,
                "detail": detail,
                "rc": rc,
                "refusal": refusal,
                "swap_before_mb": sw0,
                "swap_after_mb": sw1,
                "swap_delta_mb": round(sw1 - sw0, 2) if sw0 is not None and sw1 is not None else None,
            }
            results.append(row)
            (out_dir / f"{spec.task_id}.txt").write_text(
                f"VERDICT: {verdict} ({wall}s)\nDETAIL: {detail}\n\nSTDOUT:\n{stdout}\n\nSTDERR:\n{stderr}\n",
                encoding="utf-8",
            )
            print(f"[{verdict:7s}] {spec.task_id:20s} {wall:6.1f}s — {detail}", flush=True)

    swap_end = swap_used_mb()
    passed = sum(1 for r in results if r["verdict"] == "PASS")
    summary = {
        "label": args.label,
        "model": args.model,
        "provider": args.provider,
        "thinking": args.thinking,
        "passed": passed,
        "total": len(results),
        "total_wall_s": round(sum(r["wall_s"] for r in results), 2),
        "swap_start_mb": swap_start,
        "swap_end_mb": swap_end,
        "results": results,
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    md = [
        f"# RE Suite v1: `{args.label}`",
        "",
        f"- **Модель:** `{args.model}` (`--provider {args.provider}`"
        + (f", `--thinking {args.thinking}`" if args.thinking else "")
        + ")",
        f"- **Итого:** **{passed}/{len(results)}** (`{summary['total_wall_s']}s`)",
        f"- **Swap:** `{swap_start} → {swap_end} MB`",
        "",
        "| Задача | Вердикт | Wall (s) | Детали | Swap Δ (MB) |",
        "| --- | :---: | ---: | --- | ---: |",
    ]
    for r in results:
        sd = f"{r['swap_delta_mb']:+.1f}" if r["swap_delta_mb"] is not None else "—"
        md.append(f"| `{r['task_id']}` | **{r['verdict']}** | {r['wall_s']:.1f} | {r['detail']} | {sd} |")
    (out_dir / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\n[done] {passed}/{len(results)} PASS -> {out_dir / 'summary.md'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="RE Suite v1 offline benchmark runner")
    ap.add_argument("--self-test", action="store_true", help="Compile all targets and verify reference solutions")
    ap.add_argument("--label", default="run", help="Run label for artifact directory")
    ap.add_argument("--provider", default="local", help="pi provider name")
    ap.add_argument("--model", default="qwen4-35b-a3b-128k", help="pi model name")
    ap.add_argument("--thinking", default="", help="Optional pi --thinking level")
    ap.add_argument("--timeout", type=int, default=300, help="Per-task timeout in seconds")
    args = ap.parse_args()
    if args.self_test:
        return run_self_test()
    return run_suite(args)


if __name__ == "__main__":
    raise SystemExit(main())
