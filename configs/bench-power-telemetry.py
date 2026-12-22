#!/usr/bin/env python3
"""Offline Apple Silicon power, CPU/GPU utilization, and thermal telemetry benchmark.

Uses macOS libIOReport.dylib + IOHIDEventSystemClient + IOAccelerator via ctypes:
- Zero third-party Python dependencies.
- Does NOT require sudo (no powermetrics needed).
- Strictly loopback-only HTTP client (refuses non-loopback URLs).

Measures three phases against a running OpenAI-compatible server on 127.0.0.1:
  1. idle         — baseline package power & die/NAND temperatures (no requests)
  2. prefill_16k  — ~16K-token cold prompt with max_tokens=16 (prefill-dominated)
  3. decode_256   — short prompt with max_tokens=256 (decode-dominated)

Outputs summary.json and raw time-series samples.jsonl to --out-dir.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.util
import datetime as dt
import ipaddress
import json
import os
import re
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


# ---------------------------------------------------------------------------
# Guard: strictly loopback only
# ---------------------------------------------------------------------------
def assert_loopback(base_url: str) -> None:
    parsed = urllib.parse.urlparse(base_url)
    host = parsed.hostname or ""
    if host == "localhost":
        return
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_loopback:
            return
    except ValueError:
        pass
    raise SystemExit(f"REFUSED: non-loopback URL '{base_url}'. Strictly offline loopback only.")


# ---------------------------------------------------------------------------
# macOS IOReport + IOHID + IOAccelerator sampler (no sudo)
# ---------------------------------------------------------------------------
class MacTelemetrySampler:
    def __init__(self) -> None:
        self.cf = ctypes.CDLL(ctypes.util.find_library("CoreFoundation"))
        self.ior = ctypes.CDLL("/usr/lib/libIOReport.dylib")
        self.iokit = ctypes.CDLL(ctypes.util.find_library("IOKit"))

        # CoreFoundation signatures
        self.cf.CFStringCreateWithCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint32]
        self.cf.CFStringCreateWithCString.restype = ctypes.c_void_p
        self.cf.CFStringGetCString.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
        self.cf.CFStringGetCString.restype = ctypes.c_bool
        self.cf.CFRelease.argtypes = [ctypes.c_void_p]
        self.cf.CFDictionaryGetValue.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.cf.CFDictionaryGetValue.restype = ctypes.c_void_p
        self.cf.CFArrayGetCount.argtypes = [ctypes.c_void_p]
        self.cf.CFArrayGetCount.restype = ctypes.c_long
        self.cf.CFArrayGetValueAtIndex.argtypes = [ctypes.c_void_p, ctypes.c_long]
        self.cf.CFArrayGetValueAtIndex.restype = ctypes.c_void_p
        self.cf.CFDictionaryCreate.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_long,
            ctypes.c_void_p,
            ctypes.c_void_p,
        ]
        self.cf.CFDictionaryCreate.restype = ctypes.c_void_p
        self.cf.CFNumberCreate.argtypes = [ctypes.c_void_p, ctypes.c_long, ctypes.c_void_p]
        self.cf.CFNumberCreate.restype = ctypes.c_void_p

        # IOReport signatures
        self.ior.IOReportCopyChannelsInGroup.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64
        ]
        self.ior.IOReportCopyChannelsInGroup.restype = ctypes.c_void_p
        self.ior.IOReportMergeChannels.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        self.ior.IOReportMergeChannels.restype = ctypes.c_void_p
        self.ior.IOReportCreateSubscription.argtypes = [
            ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p), ctypes.c_uint64, ctypes.c_void_p
        ]
        self.ior.IOReportCreateSubscription.restype = ctypes.c_void_p
        self.ior.IOReportCreateSamples.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        self.ior.IOReportCreateSamples.restype = ctypes.c_void_p
        self.ior.IOReportCreateSamplesDelta.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        self.ior.IOReportCreateSamplesDelta.restype = ctypes.c_void_p
        self.ior.IOReportChannelGetGroup.argtypes = [ctypes.c_void_p]
        self.ior.IOReportChannelGetGroup.restype = ctypes.c_void_p
        self.ior.IOReportChannelGetSubGroup.argtypes = [ctypes.c_void_p]
        self.ior.IOReportChannelGetSubGroup.restype = ctypes.c_void_p
        self.ior.IOReportChannelGetChannelName.argtypes = [ctypes.c_void_p]
        self.ior.IOReportChannelGetChannelName.restype = ctypes.c_void_p
        self.ior.IOReportChannelGetUnitLabel.argtypes = [ctypes.c_void_p]
        self.ior.IOReportChannelGetUnitLabel.restype = ctypes.c_void_p
        self.ior.IOReportSimpleGetIntegerValue.argtypes = [ctypes.c_void_p, ctypes.c_int32]
        self.ior.IOReportSimpleGetIntegerValue.restype = ctypes.c_int64
        self.ior.IOReportStateGetCount.argtypes = [ctypes.c_void_p]
        self.ior.IOReportStateGetCount.restype = ctypes.c_int32
        self.ior.IOReportStateGetNameForIndex.argtypes = [ctypes.c_void_p, ctypes.c_int32]
        self.ior.IOReportStateGetNameForIndex.restype = ctypes.c_void_p
        self.ior.IOReportStateGetResidency.argtypes = [ctypes.c_void_p, ctypes.c_int32]
        self.ior.IOReportStateGetResidency.restype = ctypes.c_int64

        # IOHID signatures
        self.iokit.IOHIDEventSystemClientCreate.argtypes = [ctypes.c_void_p]
        self.iokit.IOHIDEventSystemClientCreate.restype = ctypes.c_void_p
        self.iokit.IOHIDEventSystemClientSetMatching.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.iokit.IOHIDEventSystemClientCopyServices.argtypes = [ctypes.c_void_p]
        self.iokit.IOHIDEventSystemClientCopyServices.restype = ctypes.c_void_p
        self.iokit.IOHIDServiceClientCopyProperty.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.iokit.IOHIDServiceClientCopyProperty.restype = ctypes.c_void_p
        self.iokit.IOHIDServiceClientCopyEvent.argtypes = [
            ctypes.c_void_p, ctypes.c_int64, ctypes.c_int32, ctypes.c_int64
        ]
        self.iokit.IOHIDServiceClientCopyEvent.restype = ctypes.c_void_p
        self.iokit.IOHIDEventGetFloatValue.argtypes = [ctypes.c_void_p, ctypes.c_int32]
        self.iokit.IOHIDEventGetFloatValue.restype = ctypes.c_double

        self._utf8 = 0x08000100
        self.k_channels = self._cfstr("IOReportChannels")
        self.k_prod = self._cfstr("Product")

        # Subscribe to Energy Model, GPU Stats, CPU Stats
        g_energy = self.ior.IOReportCopyChannelsInGroup(self._cfstr("Energy Model"), None, 0, 0, 0)
        g_gpu = self.ior.IOReportCopyChannelsInGroup(self._cfstr("GPU Stats"), None, 0, 0, 0)
        g_cpu = self.ior.IOReportCopyChannelsInGroup(self._cfstr("CPU Stats"), None, 0, 0, 0)
        if g_gpu:
            self.ior.IOReportMergeChannels(g_energy, g_gpu, None)
        if g_cpu:
            self.ior.IOReportMergeChannels(g_energy, g_cpu, None)
        self.sub_ch = ctypes.c_void_p()
        self.sub = self.ior.IOReportCreateSubscription(None, g_energy, ctypes.byref(self.sub_ch), 0, None)
        if not self.sub:
            raise RuntimeError("Failed to create IOReport subscription")

        # Init IOHID thermal client
        k_type_cb = ctypes.c_void_p.in_dll(self.cf, "kCFTypeDictionaryKeyCallBacks")
        v_type_cb = ctypes.c_void_p.in_dll(self.cf, "kCFTypeDictionaryValueCallBacks")
        page = ctypes.c_int(0xFF00)
        usage = ctypes.c_int(5)
        keys = (ctypes.c_void_p * 2)(self._cfstr("PrimaryUsagePage"), self._cfstr("PrimaryUsage"))
        vals = (ctypes.c_void_p * 2)(
            self.cf.CFNumberCreate(None, 9, ctypes.byref(page)),
            self.cf.CFNumberCreate(None, 9, ctypes.byref(usage)),
        )
        matching = self.cf.CFDictionaryCreate(None, keys, vals, 2, ctypes.byref(k_type_cb), ctypes.byref(v_type_cb))
        self.hid_client = self.iokit.IOHIDEventSystemClientCreate(None)
        self.iokit.IOHIDEventSystemClientSetMatching(self.hid_client, matching)

    def _cfstr(self, s: str) -> ctypes.c_void_p:
        return self.cf.CFStringCreateWithCString(None, s.encode("utf-8"), self._utf8)

    def _pystr(self, ptr: int | None) -> str:
        if not ptr:
            return ""
        buf = ctypes.create_string_buffer(256)
        if self.cf.CFStringGetCString(ptr, buf, 256, self._utf8):
            return buf.value.decode("utf-8", errors="replace")
        return ""

    @staticmethod
    def _to_mj(val: int, unit: str) -> float:
        u = unit.strip()
        if u == "nJ":
            return val / 1e6
        if u == "uJ":
            return val / 1e3
        if u == "mJ":
            return float(val)
        if u == "J":
            return val * 1e3
        return float(val)

    def take_raw_sample(self) -> tuple[float, ctypes.c_void_p]:
        return time.monotonic(), self.ior.IOReportCreateSamples(self.sub, self.sub_ch, None)

    def read_temps(self) -> dict[str, float | None]:
        services = self.iokit.IOHIDEventSystemClientCopyServices(self.hid_client)
        if not services:
            return {"die_avg_c": None, "die_max_c": None, "nand_c": None, "batt_c": None}
        cnt = self.cf.CFArrayGetCount(services)
        die_vals: list[float] = []
        nand_vals: list[float] = []
        batt_vals: list[float] = []
        for i in range(cnt):
            svc = self.cf.CFArrayGetValueAtIndex(services, i)
            name = self._pystr(self.iokit.IOHIDServiceClientCopyProperty(svc, self.k_prod))
            ev = self.iokit.IOHIDServiceClientCopyEvent(svc, 15, 0, 0)
            if not ev:
                continue
            temp = self.iokit.IOHIDEventGetFloatValue(ev, 15 << 16)
            self.cf.CFRelease(ev)
            if not (5.0 < temp < 125.0):
                continue
            if name.startswith("PMU tdie"):
                die_vals.append(temp)
            elif "NAND" in name:
                nand_vals.append(temp)
            elif "gas gauge battery" in name:
                batt_vals.append(temp)
        self.cf.CFRelease(services)
        return {
            "die_avg_c": round(sum(die_vals) / len(die_vals), 2) if die_vals else None,
            "die_max_c": round(max(die_vals), 2) if die_vals else None,
            "nand_c": round(sum(nand_vals) / len(nand_vals), 2) if nand_vals else None,
            "batt_c": round(sum(batt_vals) / len(batt_vals), 2) if batt_vals else None,
        }

    def read_ioacc(self) -> dict[str, int | None]:
        try:
            out = subprocess.check_output(
                ["ioreg", "-r", "-c", "IOAccelerator", "-d", "1"],
                text=True,
                stderr=subprocess.DEVNULL,
                timeout=2,
            )
            m_util = re.search(r'"Device Utilization %"=(\d+)', out)
            m_inuse = re.search(r'"In use system memory"=(\d+)', out)
            return {
                "gpu_ioacc_util_pct": int(m_util.group(1)) if m_util else None,
                "gpu_in_use_bytes": int(m_inuse.group(1)) if m_inuse else None,
            }
        except Exception:
            return {"gpu_ioacc_util_pct": None, "gpu_in_use_bytes": None}

    def compute_delta(self, t1: float, s1: ctypes.c_void_p, t2: float, s2: ctypes.c_void_p) -> dict[str, Any]:
        dt_s = max(t2 - t1, 1e-6)
        delta = self.ior.IOReportCreateSamplesDelta(s1, s2, None)
        arr = self.cf.CFDictionaryGetValue(delta, self.k_channels)
        n = self.cf.CFArrayGetCount(arr) if arr else 0

        energy_mj: dict[str, float] = {}
        gpu_active_pct: float | None = None
        cpu_active: dict[str, float] = {}

        for i in range(n):
            c = self.cf.CFArrayGetValueAtIndex(arr, i)
            grp = self._pystr(self.ior.IOReportChannelGetGroup(c))
            subg = self._pystr(self.ior.IOReportChannelGetSubGroup(c))
            name = self._pystr(self.ior.IOReportChannelGetChannelName(c))
            unit = self._pystr(self.ior.IOReportChannelGetUnitLabel(c))

            if grp == "Energy Model" and name in ("CPU Energy", "GPU0", "ANE0", "DRAM0", "MCPU0", "MCPU1", "PCPU", "GPU Energy"):
                val = self.ior.IOReportSimpleGetIntegerValue(c, 0)
                if val >= 0:
                    energy_mj[name] = self._to_mj(val, unit)
            elif grp == "GPU Stats" and subg == "GPU Performance States" and name == "GPUPH":
                scnt = self.ior.IOReportStateGetCount(c)
                tot = 0
                off = 0
                for j in range(scnt):
                    sn = self._pystr(self.ior.IOReportStateGetNameForIndex(c, j))
                    rv = max(0, self.ior.IOReportStateGetResidency(c, j))
                    tot += rv
                    if sn in ("OFF", "IDLE", "DOWN"):
                        off += rv
                if tot > 0:
                    gpu_active_pct = round(100.0 * (tot - off) / tot, 2)
            elif grp == "CPU Stats" and subg == "CPU Complex Performance States" and name in ("MCPU0", "MCPU1", "PCPU"):
                scnt = self.ior.IOReportStateGetCount(c)
                tot = 0
                idle = 0
                for j in range(scnt):
                    sn = self._pystr(self.ior.IOReportStateGetNameForIndex(c, j))
                    rv = max(0, self.ior.IOReportStateGetResidency(c, j))
                    tot += rv
                    if sn in ("IDLE", "DOWN", "OFF"):
                        idle += rv
                if tot > 0:
                    cpu_active[name] = round(100.0 * (tot - idle) / tot, 2)

        self.cf.CFRelease(delta)

        # Note: on Apple M5 Pro / macOS 26.6 without sudo, CPU Energy / GPU0 / ANE0 / DRAM0
        # remain frozen; only 'GPU Energy' (nJ) updates in real time without root.
        gpu_live_mj = energy_mj.get("GPU Energy", 0.0)
        cpu_mj = energy_mj.get("CPU Energy", 0.0)
        ane_mj = energy_mj.get("ANE0", 0.0)
        dram_mj = energy_mj.get("DRAM0", 0.0)
        soc_frozen = (cpu_mj == 0.0 and ane_mj == 0.0 and dram_mj == 0.0)
        total_mj = gpu_live_mj if soc_frozen else (cpu_mj + gpu_live_mj + ane_mj + dram_mj)

        cpu_w = cpu_mj / 1000.0 / dt_s
        gpu_w = gpu_live_mj / 1000.0 / dt_s
        ane_w = ane_mj / 1000.0 / dt_s
        dram_w = dram_mj / 1000.0 / dt_s
        total_w = total_mj / 1000.0 / dt_s

        # Weighted avg across 3 M5 Pro clusters (6+6+6 cores)
        cpu_avg_active = round(sum(cpu_active.values()) / len(cpu_active), 2) if cpu_active else None

        return {
            "ts": round(time.time(), 3),
            "dt_s": round(dt_s, 4),
            "cpu_w": None if soc_frozen else round(cpu_w, 3),
            "gpu_w": round(gpu_w, 3),
            "ane_w": None if soc_frozen else round(ane_w, 3),
            "dram_w": None if soc_frozen else round(dram_w, 3),
            "total_w": round(total_w, 3),
            "soc_power_available": not soc_frozen,
            "cpu_j": 0.0 if soc_frozen else round(cpu_mj / 1000.0, 4),
            "gpu_j": round(gpu_live_mj / 1000.0, 4),
            "ane_j": 0.0 if soc_frozen else round(ane_mj / 1000.0, 4),
            "dram_j": 0.0 if soc_frozen else round(dram_mj / 1000.0, 4),
            "total_j": round(total_mj / 1000.0, 4),
            "gpu_active_pct": gpu_active_pct,
            "cpu_active_pct": cpu_avg_active,
            "cpu_clusters_pct": cpu_active,
        }

    def release(self, sample: ctypes.c_void_p) -> None:
        self.cf.CFRelease(sample)


class BackgroundRecorder:
    def __init__(self, sampler: MacTelemetrySampler, interval_s: float = 0.25) -> None:
        self.sampler = sampler
        self.interval_s = interval_s
        self._phase = "init"
        self._stop = threading.Event()
        self._lock = threading.Lock()
        self.samples: list[dict[str, Any]] = []
        self._thread = threading.Thread(target=self._run, daemon=True)

    def set_phase(self, phase: str) -> None:
        with self._lock:
            self._phase = phase

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._thread.join(timeout=5)

    def _run(self) -> None:
        t_prev, s_prev = self.sampler.take_raw_sample()
        try:
            while not self._stop.wait(self.interval_s):
                t_cur, s_cur = self.sampler.take_raw_sample()
                rec = self.sampler.compute_delta(t_prev, s_prev, t_cur, s_cur)
                temps = self.sampler.read_temps()
                ioacc = self.sampler.read_ioacc()
                with self._lock:
                    phase = self._phase
                rec["phase"] = phase
                rec.update(temps)
                rec.update(ioacc)
                self.samples.append(rec)
                self.sampler.release(s_prev)
                t_prev, s_prev = t_cur, s_cur
        finally:
            self.sampler.release(s_prev)


# ---------------------------------------------------------------------------
# System helpers
# ---------------------------------------------------------------------------
def get_swap_used_mb() -> float:
    out = subprocess.check_output(["sysctl", "-n", "vm.swapusage"], text=True)
    m = re.search(r"used\s*=\s*([0-9.]+)([MGT])", out)
    if not m:
        return 0.0
    val = float(m.group(1))
    unit = m.group(2)
    return val * (1024.0 if unit == "G" else (1024.0 * 1024.0 if unit == "T" else 1.0))


def get_process_tree_rss_gib(root_pid: int | None) -> float | None:
    if not root_pid:
        return None
    try:
        out = subprocess.check_output(["ps", "-axo", "pid=,ppid=,rss="], text=True)
    except Exception:
        return None
    rows: dict[int, tuple[int, int]] = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 3:
            pid, ppid, rss = int(parts[0]), int(parts[1]), int(parts[2])
            rows[pid] = (ppid, rss)
    if root_pid not in rows:
        return None
    # BFS descendants
    tree = {root_pid}
    changed = True
    while changed:
        changed = False
        for pid, (ppid, _) in rows.items():
            if ppid in tree and pid not in tree:
                tree.add(pid)
                changed = True
    total_kb = sum(rows[p][1] for p in tree)
    return round(total_kb / (1024.0 * 1024.0), 2)


def check_sockets(root_pid: int | None) -> list[str]:
    if not root_pid:
        return []
    try:
        out = subprocess.check_output(
            ["lsof", "-nP", "-iTCP", "-sTCP:LISTEN", "-a", "-p", str(root_pid)],
            text=True,
            stderr=subprocess.DEVNULL,
        )
        return [ln.strip() for ln in out.splitlines()[1:] if ln.strip()]
    except Exception:
        return []


def build_long_prompt(target_tokens: int = 16000, run_tag: str = "r0") -> str:
    # Log lines with digits/punctuation tokenize at ~2.1-2.2 chars/token across Qwen/Gemma/Muse
    lines = [
        f"BENCH_TAG={run_tag} — Analyze the system telemetry log below and reply with exactly one short sentence summarizing the peak event."
    ]
    i = 0
    approx_chars = len(lines[0])
    target_chars = int(target_tokens * 2.15)
    while approx_chars < target_chars:
        line = (
            f"[{i:05d}] svc=scheduler node=m5-{i % 18:02d} region=local "
            f"latency_ms={(i * 37) % 199 + 12} mem_mib={(i * 97) % 4096 + 512} "
            f"queue={(i * 13) % 64} status={'OK' if i % 29 else 'WARN'}"
        )
        lines.append(line)
        approx_chars += len(line) + 1
        i += 1
    lines.append("Question: In one short sentence, what node pattern appears most often in this log?")
    return "\n".join(lines)


def stream_chat_completion(
    base_url: str,
    prompt: str,
    max_tokens: int,
    temperature: float = 0.0,
    timeout_s: float = 300.0,
    model_name: str = "local",
) -> dict[str, Any]:
    url = base_url.rstrip("/") + "/v1/chat/completions"
    payload = {
        "model": model_name,
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json", "Accept": "text/event-stream"},
        method="POST",
    )

    t_start = time.monotonic()
    t_first: float | None = None
    t_end: float | None = None
    chunks = 0
    usage: dict[str, Any] = {}
    timings: dict[str, Any] = {}
    text_parts: list[str] = []

    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        for raw in resp:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line or not line.startswith("data:"):
                continue
            body = line[5:].strip()
            if body == "[DONE]":
                break
            try:
                obj = json.loads(body)
            except json.JSONDecodeError:
                continue
            if obj.get("usage"):
                usage = obj["usage"]
            if obj.get("timings"):
                timings = obj["timings"]
            choices = obj.get("choices") or []
            if choices:
                delta = choices[0].get("delta") or {}
                tok = (delta.get("content") or "") + (delta.get("reasoning_content") or "")
                if tok:
                    now = time.monotonic()
                    if t_first is None:
                        t_first = now
                    t_end = now
                    chunks += 1
                    text_parts.append(tok)

    t_done = time.monotonic()
    ttft_s = (t_first - t_start) if t_first is not None else (t_done - t_start)
    gen_s = ((t_end - t_first) if (t_end is not None and t_first is not None) else 0.0)
    total_s = t_done - t_start

    prompt_tok = int(usage.get("prompt_tokens") or timings.get("prompt_n") or 0)
    comp_tok = int(usage.get("completion_tokens") or timings.get("predicted_n") or chunks)
    pp_tps = (prompt_tok / ttft_s) if (prompt_tok > 0 and ttft_s > 0) else None
    tg_tps = ((comp_tok - 1) / gen_s) if (comp_tok > 1 and gen_s > 0) else None

    return {
        "total_s": round(total_s, 3),
        "ttft_s": round(ttft_s, 3),
        "gen_s": round(gen_s, 3),
        "prompt_tokens": prompt_tok,
        "completion_tokens": comp_tok,
        "chunks": chunks,
        "pp_tps": round(pp_tps, 1) if pp_tps else None,
        "tg_tps": round(tg_tps, 1) if tg_tps else None,
        "timings": timings,
    }


def summarize_phase(samples: list[dict[str, Any]], phase: str, idle_total_w: float | None = None) -> dict[str, Any]:
    ps = [s for s in samples if s["phase"] == phase]
    if not ps:
        return {}
    dur = sum(s["dt_s"] for s in ps)
    cpu_j = sum(s["cpu_j"] for s in ps)
    gpu_j = sum(s["gpu_j"] for s in ps)
    ane_j = sum(s["ane_j"] for s in ps)
    dram_j = sum(s["dram_j"] for s in ps)
    total_j = sum(s["total_j"] for s in ps)

    def avg(key: str) -> float | None:
        vals = [s[key] for s in ps if s.get(key) is not None]
        return round(sum(vals) / len(vals), 2) if vals else None

    def mx(key: str) -> float | None:
        vals = [s[key] for s in ps if s.get(key) is not None]
        return round(max(vals), 2) if vals else None

    avg_total_w = total_j / dur if dur > 0 else 0.0
    out: dict[str, Any] = {
        "samples": len(ps),
        "duration_s": round(dur, 3),
        "cpu_w_avg": round(cpu_j / dur, 2) if dur > 0 else None,
        "gpu_w_avg": round(gpu_j / dur, 2) if dur > 0 else None,
        "ane_w_avg": round(ane_j / dur, 2) if dur > 0 else None,
        "dram_w_avg": round(dram_j / dur, 2) if dur > 0 else None,
        "total_w_avg": round(avg_total_w, 2),
        "total_w_peak": mx("total_w"),
        "gpu_w_peak": mx("gpu_w"),
        "cpu_w_peak": mx("cpu_w"),
        "cpu_j": round(cpu_j, 2),
        "gpu_j": round(gpu_j, 2),
        "ane_j": round(ane_j, 2),
        "dram_j": round(dram_j, 2),
        "total_j": round(total_j, 2),
        "gpu_active_pct_avg": avg("gpu_active_pct"),
        "gpu_ioacc_pct_avg": avg("gpu_ioacc_util_pct"),
        "cpu_active_pct_avg": avg("cpu_active_pct"),
        "die_avg_c": avg("die_avg_c"),
        "die_max_c": mx("die_max_c"),
        "nand_avg_c": avg("nand_c"),
        "nand_max_c": mx("nand_c"),
        "batt_c": avg("batt_c"),
    }
    if idle_total_w is not None:
        out["delta_w_avg"] = round(avg_total_w - idle_total_w, 2)
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Apple Silicon power & thermal telemetry benchmark")
    ap.add_argument("--base-url", default="http://127.0.0.1:8080")
    ap.add_argument("--engine-label", required=True)
    ap.add_argument("--model-name", default="local")
    ap.add_argument("--server-pid", type=int, default=None)
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--idle-s", type=float, default=3.0)
    ap.add_argument("--decode-tokens", type=int, default=256)
    ap.add_argument("--decode-runs", type=int, default=2)
    ap.add_argument("--prefill-tokens", type=int, default=16000)
    ap.add_argument("--prefill-runs", type=int, default=1)
    ap.add_argument("--skip-prefill", action="store_true")
    ap.add_argument("--interval-s", type=float, default=0.25)
    ap.add_argument("--timeout-s", type=float, default=300.0)
    args = ap.parse_args()

    assert_loopback(args.base_url)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    sampler = MacTelemetrySampler()
    rec = BackgroundRecorder(sampler, interval_s=args.interval_s)

    swap_before = get_swap_used_mb()
    rss_before = get_process_tree_rss_gib(args.server_pid)
    sockets = check_sockets(args.server_pid)

    print(f"[power] {args.engine_label}")
    print(f"[power] swap_before={swap_before:.1f} MB rss_before={rss_before} GiB sockets={len(sockets)}")

    # Warmup (not recorded)
    print("[power] warmup...")
    _ = stream_chat_completion(
        args.base_url,
        "Reply with OK.",
        max_tokens=16,
        temperature=0.0,
        timeout_s=args.timeout_s,
        model_name=args.model_name,
    )

    rec.start()
    decode_results: list[dict[str, Any]] = []
    prefill_results: list[dict[str, Any]] = []

    try:
        # 1. Idle baseline
        print(f"[power] phase=idle ({args.idle_s}s)...")
        rec.set_phase("idle")
        time.sleep(args.idle_s)

        # 2. Decode phase (short prompt, 256 tokens)
        decode_prompt = (
            "Write a clean, well-commented Python implementation of an LRU cache using "
            "collections.OrderedDict, then briefly explain time complexity of get and put."
        )
        print(f"[power] phase=decode ({args.decode_runs}x max_tokens={args.decode_tokens})...")
        rec.set_phase("decode")
        for r in range(args.decode_runs):
            res = stream_chat_completion(
                args.base_url,
                decode_prompt,
                max_tokens=args.decode_tokens,
                temperature=0.0,
                timeout_s=args.timeout_s,
                model_name=args.model_name,
            )
            decode_results.append(res)
            print(f"  decode[{r}]: {res['completion_tokens']} tok, tg={res['tg_tps']} t/s, {res['total_s']}s")

        # Short cooldown
        rec.set_phase("cooldown")
        time.sleep(2.0)

        # 3. Prefill phase (~16K cold prompt, max_tokens=16)
        if not args.skip_prefill:
            print(f"[power] phase=prefill ({args.prefill_runs}x ~{args.prefill_tokens} tok)...")
            rec.set_phase("prefill")
            for r in range(args.prefill_runs):
                tag = f"pwr-{int(time.time())}-{r}"
                lp = build_long_prompt(target_tokens=args.prefill_tokens, run_tag=tag)
                res = stream_chat_completion(
                    args.base_url,
                    lp,
                    max_tokens=16,
                    temperature=0.0,
                    timeout_s=args.timeout_s,
                    model_name=args.model_name,
                )
                prefill_results.append(res)
                print(
                    f"  prefill[{r}]: {res['prompt_tokens']} tok, ttft={res['ttft_s']}s, "
                    f"pp={res['pp_tps']} t/s"
                )
    finally:
        rec.stop()

    swap_after = get_swap_used_mb()
    rss_after = get_process_tree_rss_gib(args.server_pid)

    idle_sum = summarize_phase(rec.samples, "idle")
    idle_w = idle_sum.get("total_w_avg")
    decode_sum = summarize_phase(rec.samples, "decode", idle_total_w=idle_w)
    prefill_sum = summarize_phase(rec.samples, "prefill", idle_total_w=idle_w)

    # Efficiency metrics
    total_decode_tok = sum(r["completion_tokens"] for r in decode_results)
    if total_decode_tok > 0 and decode_sum.get("total_j") is not None:
        decode_sum["j_per_tok"] = round(decode_sum["total_j"] / total_decode_tok, 3)
        decode_sum["tok_per_wh"] = round(total_decode_tok / (decode_sum["total_j"] / 3600.0), 1) if decode_sum["total_j"] > 0 else None
        decode_sum["total_tokens"] = total_decode_tok
    if decode_results:
        tg_vals = [r["tg_tps"] for r in decode_results if r.get("tg_tps")]
        decode_sum["tg_tps_avg"] = round(sum(tg_vals) / len(tg_vals), 1) if tg_vals else None
        if decode_sum.get("tg_tps_avg") and decode_sum.get("total_w_avg"):
            decode_sum["tok_s_per_w"] = round(decode_sum["tg_tps_avg"] / decode_sum["total_w_avg"], 2)

    total_prefill_tok = sum(r["prompt_tokens"] for r in prefill_results)
    if total_prefill_tok > 0 and prefill_sum.get("total_j") is not None:
        prefill_sum["j_per_1k_tok"] = round(prefill_sum["total_j"] / (total_prefill_tok / 1000.0), 2)
        prefill_sum["total_prompt_tokens"] = total_prefill_tok
    if prefill_results:
        pp_vals = [r["pp_tps"] for r in prefill_results if r.get("pp_tps")]
        prefill_sum["pp_tps_avg"] = round(sum(pp_vals) / len(pp_vals), 1) if pp_vals else None

    summary = {
        "timestamp": dt.datetime.now().isoformat(timespec="seconds"),
        "telemetry_source": "ioreport-nosudo (live GPU Energy nJ + CPU/GPU Stats + IOHID thermal)",
        "engine_label": args.engine_label,
        "base_url": args.base_url,
        "swap_before_mb": round(swap_before, 1),
        "swap_after_mb": round(swap_after, 1),
        "swap_delta_mb": round(swap_after - swap_before, 1),
        "rss_before_gib": rss_before,
        "rss_after_gib": rss_after,
        "listen_sockets": sockets,
        "idle": idle_sum,
        "decode": decode_sum,
        "prefill": prefill_sum,
        "decode_runs": decode_results,
        "prefill_runs": prefill_results,
    }

    with open(out_dir / "samples.jsonl", "w", encoding="utf-8") as f:
        for s in rec.samples:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    with open(out_dir / "summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"[power] saved -> {out_dir}")
    print(
        f"  IDLE:    gpu={idle_sum.get('gpu_w_avg')}W | gpu_act={idle_sum.get('gpu_active_pct_avg')}% "
        f"cpu_act={idle_sum.get('cpu_active_pct_avg')}% die={idle_sum.get('die_avg_c')}C nand={idle_sum.get('nand_avg_c')}C"
    )
    print(
        f"  DECODE:  tg={decode_sum.get('tg_tps_avg')} t/s | gpu={decode_sum.get('gpu_w_avg')}W "
        f"(peak {decode_sum.get('gpu_w_peak')}W) | {decode_sum.get('j_per_tok')} J/tok | {decode_sum.get('tok_s_per_w')} tok/s/W | "
        f"gpu_act={decode_sum.get('gpu_active_pct_avg')}% cpu_act={decode_sum.get('cpu_active_pct_avg')}% "
        f"die={decode_sum.get('die_avg_c')}/{decode_sum.get('die_max_c')}C nand={decode_sum.get('nand_max_c')}C"
    )
    if prefill_sum:
        print(
            f"  PREFILL: pp={prefill_sum.get('pp_tps_avg')} t/s | gpu={prefill_sum.get('gpu_w_avg')}W "
            f"(peak {prefill_sum.get('gpu_w_peak')}W) | {prefill_sum.get('j_per_1k_tok')} J/1K | "
            f"gpu_act={prefill_sum.get('gpu_active_pct_avg')}% cpu_act={prefill_sum.get('cpu_active_pct_avg')}% "
            f"die={prefill_sum.get('die_avg_c')}/{prefill_sum.get('die_max_c')}C nand={prefill_sum.get('nand_max_c')}C"
        )


if __name__ == "__main__":
    main()
