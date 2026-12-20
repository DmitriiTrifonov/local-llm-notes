#!/usr/bin/env python3
"""
Единый офлайн-бенчмарк для локальных OpenAI-compatible HTTP API серверов
(llama-server, mlx_lm.server, Strata и др.).

Требования приватности и переносимости:
- Только стандартная библиотека Python 3 (0 внешних зависимостей).
- Строго loopback (127.0.0.1 / localhost / ::1) — внешние хосты блокируются.
- Снимает клиентские потоковые метрики (TTFT, decode tg t/s, ITL, эффективный pp t/s),
  серверные timings (если отдаются), эффект prefix cache, vm.swapusage, питание,
  RSS и проверку сетевых сокетов процесса (lsof).
"""

from __future__ import annotations

import argparse
import datetime as dt
import http.client
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}


def ensure_loopback(base_url: str) -> urllib.parse.ParseResult:
    parsed = urllib.parse.urlparse(base_url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported scheme in --base-url: {base_url}")
    host = (parsed.hostname or "").lower()
    if host not in LOOPBACK_HOSTS:
        raise ValueError(
            f"Refusing non-loopback host '{host}'. "
            f"Only offline local servers ({', '.join(sorted(LOOPBACK_HOSTS))}) are allowed."
        )
    return parsed


def run_cmd(cmd: list[str]) -> str:
    try:
        out = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True, timeout=10)
        return out.strip()
    except Exception as exc:
        return f"<unavailable: {exc}>"


def sanitize_text(text: str) -> str:
    """Обезличивает домашнюю директорию и локальное имя пользователя перед сохранением в артефакты."""
    home = os.path.expanduser("~")
    if home and home != "~":
        text = text.replace(home, "$HOME")
    user = os.environ.get("USER") or ""
    if user:
        text = text.replace(user, "<user>")
    return text


def get_system_snapshot(server_pid: int | None = None) -> dict[str, Any]:
    snap: dict[str, Any] = {
        "timestamp": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "power": run_cmd(["pmset", "-g", "batt"]),
        "swap": run_cmd(["sysctl", "vm.swapusage"]),
        "wired_limit_mb": run_cmd(["sysctl", "-n", "iogpu.wired_limit_mb"]),
    }
    if server_pid is not None:
        rss_kb_raw = run_cmd(["ps", "-o", "rss=", "-p", str(server_pid)])
        try:
            rss_mib = round(int(rss_kb_raw.strip()) / 1024.0, 1)
        except Exception:
            rss_mib = None
        snap["server_pid"] = server_pid
        snap["server_rss_mib"] = rss_mib
        snap["server_lsof"] = sanitize_text(run_cmd(["lsof", "-a", "-i", "-P", "-n", "-p", str(server_pid)]))
    return snap


def http_get_text(url: str, timeout: float = 10.0) -> tuple[int, str]:
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", errors="replace")
    except Exception as exc:
        return 0, str(exc)


def detect_model(base_url: str) -> str:
    status, body = http_get_text(f"{base_url.rstrip('/')}/v1/models", timeout=10.0)
    if status != 200:
        raise RuntimeError(f"Failed to query /v1/models (status={status}): {body[:300]}")
    data = json.loads(body)
    models = data.get("data") or []
    if not models:
        raise RuntimeError(f"/v1/models returned empty list: {body[:300]}")
    return str(models[0].get("id") or "default")


def build_filler_block(target_chars: int, salt: str) -> str:
    """Генерирует воспроизводимый структурированный текст заданной длины в символах."""
    lines: list[str] = [f"Archive session tag: {salt}\n"]
    i = 1
    total = len(lines[0])
    while total < target_chars:
        line = (
            f"Entry {i:04d} | module=router-{(i * 3) % 19:02d} | "
            f"latency_ms={(i * 37) % 450:03d} | region=node-{(i * 5) % 11:02d} | "
            f"note=Routine diagnostic telemetry snapshot without anomalies.\n"
        )
        lines.append(line)
        total += len(line)
        i += 1
    return "".join(lines)


def stream_chat_completion(
    parsed_url: urllib.parse.ParseResult,
    payload: dict[str, Any],
    timeout: float = 600.0,
) -> dict[str, Any]:
    """Отправляет streaming POST /v1/chat/completions и точно замеряет TTFT, ITL, tg/pp."""
    host = parsed_url.hostname or "127.0.0.1"
    port = parsed_url.port or (443 if parsed_url.scheme == "https" else 80)
    base_path = parsed_url.path.rstrip("/")
    path = f"{base_path}/v1/chat/completions"

    body_bytes = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
        "Connection": "close",
    }

    conn_cls = (
        http.client.HTTPSConnection if parsed_url.scheme == "https" else http.client.HTTPConnection
    )
    conn = conn_cls(host, port, timeout=timeout)

    t_start = time.perf_counter()
    t_first_token: float | None = None
    t_first_content: float | None = None
    t_last_token: float | None = None

    chunk_events = 0
    content_chunks = 0
    reasoning_chunks = 0
    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    usage: dict[str, Any] = {}
    timings: dict[str, Any] = {}
    finish_reason: str | None = None
    http_status = 0

    try:
        conn.request("POST", path, body=body_bytes, headers=headers)
        resp = conn.getresponse()
        http_status = resp.status
        if http_status != 200:
            err_body = resp.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"HTTP {http_status}: {err_body[:500]}")

        while True:
            raw_line = resp.readline()
            if not raw_line:
                break
            line = raw_line.decode("utf-8", errors="replace").strip()
            if not line or line.startswith(":"):
                continue
            if not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                obj = json.loads(data_str)
            except json.JSONDecodeError:
                continue

            if isinstance(obj.get("usage"), dict):
                usage = obj["usage"]
            if isinstance(obj.get("timings"), dict):
                timings = obj["timings"]

            choices = obj.get("choices") or []
            if not choices:
                continue
            choice0 = choices[0]
            if choice0.get("finish_reason"):
                finish_reason = choice0["finish_reason"]
            delta = choice0.get("delta") or {}
            c_txt = delta.get("content") or ""
            r_txt = delta.get("reasoning_content") or delta.get("reasoning") or ""

            now = time.perf_counter()
            if c_txt or r_txt:
                chunk_events += 1
                if t_first_token is None:
                    t_first_token = now
                t_last_token = now
            if c_txt:
                content_chunks += 1
                if t_first_content is None:
                    t_first_content = now
                content_parts.append(c_txt)
            if r_txt:
                reasoning_chunks += 1
                reasoning_parts.append(r_txt)
    finally:
        conn.close()

    t_end = time.perf_counter()

    ttft_ms = (t_first_token - t_start) * 1000.0 if t_first_token is not None else None
    ttft_content_ms = (t_first_content - t_start) * 1000.0 if t_first_content is not None else None
    total_ms = (t_end - t_start) * 1000.0

    # Определяем число токенов (приоритет: usage -> timings -> SSE chunks)
    prompt_tokens = usage.get("prompt_tokens")
    if prompt_tokens is None and timings:
        prompt_tokens = (timings.get("cache_n") or 0) + (timings.get("prompt_n") or 0)
        if prompt_tokens == 0:
            prompt_tokens = None

    completion_tokens = usage.get("completion_tokens")
    if completion_tokens is None and timings:
        completion_tokens = timings.get("predicted_n")
    if completion_tokens is None:
        completion_tokens = chunk_events

    decode_end = t_last_token if t_last_token is not None else t_end
    decode_ms = (
        (decode_end - t_first_token) * 1000.0
        if t_first_token is not None and decode_end > t_first_token
        else None
    )

    # Клиентский tg t/s: (N - 1) токенов за время после первого токена
    tg_tps: float | None = None
    itl_ms: float | None = None
    if decode_ms and decode_ms > 0 and completion_tokens and completion_tokens > 1:
        gen_steps = completion_tokens - 1
        tg_tps = gen_steps / (decode_ms / 1000.0)
        itl_ms = decode_ms / gen_steps

    # Эффективный клиентский pp t/s = prompt_tokens / TTFT
    pp_eff_tps: float | None = None
    if ttft_ms and ttft_ms > 0 and prompt_tokens:
        pp_eff_tps = prompt_tokens / (ttft_ms / 1000.0)

    # Серверные тайминги (llama-server отдаёт точные pp/tg/cache_n)
    server_pp_tps = timings.get("prompt_per_second") if timings else None
    server_tg_tps = timings.get("predicted_per_second") if timings else None
    server_cache_n = timings.get("cache_n") if timings else None
    server_prompt_n = timings.get("prompt_n") if timings else None

    return {
        "http_status": http_status,
        "finish_reason": finish_reason,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "sse_chunks": chunk_events,
        "content_chunks": content_chunks,
        "reasoning_chunks": reasoning_chunks,
        "ttft_ms": round(ttft_ms, 2) if ttft_ms is not None else None,
        "ttft_content_ms": round(ttft_content_ms, 2) if ttft_content_ms is not None else None,
        "decode_ms": round(decode_ms, 2) if decode_ms is not None else None,
        "total_ms": round(total_ms, 2),
        "pp_eff_tps": round(pp_eff_tps, 2) if pp_eff_tps is not None else None,
        "tg_tps": round(tg_tps, 2) if tg_tps is not None else None,
        "itl_ms": round(itl_ms, 2) if itl_ms is not None else None,
        "server_pp_tps": round(server_pp_tps, 2) if server_pp_tps is not None else None,
        "server_tg_tps": round(server_tg_tps, 2) if server_tg_tps is not None else None,
        "server_cache_n": server_cache_n,
        "server_prompt_n": server_prompt_n,
        "content_preview": "".join(content_parts)[:160],
        "reasoning_preview": "".join(reasoning_parts)[:120],
    }


def make_payload(
    model: str,
    messages: list[dict[str, str]],
    max_tokens: int,
    temperature: float,
    include_usage: bool,
    disable_thinking: bool,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
    }
    if include_usage:
        payload["stream_options"] = {"include_usage": True}
    if disable_thinking:
        payload["chat_template_kwargs"] = {"enable_thinking": False}
    return payload


def mean_std(values: list[float | int | None]) -> tuple[float | None, float | None]:
    clean = [float(v) for v in values if v is not None]
    if not clean:
        return None, None
    if len(clean) == 1:
        return round(clean[0], 2), 0.0
    return round(statistics.mean(clean), 2), round(statistics.stdev(clean), 2)


def fmt_ms(mean_v: float | None, std_v: float | None) -> str:
    if mean_v is None:
        return "—"
    if std_v and std_v > 0:
        return f"{mean_v:.1f} ± {std_v:.1f}"
    return f"{mean_v:.1f}"


def fmt_num(mean_v: float | None, std_v: float | None) -> str:
    if mean_v is None:
        return "—"
    if std_v and std_v > 0:
        return f"{mean_v:.2f} ± {std_v:.2f}"
    return f"{mean_v:.2f}"


def build_scenarios(
    suite: str,
    runs: int,
    max_tokens: int,
    session_id: str,
) -> list[dict[str, Any]]:
    """
    Собирает список сценариев.
    Оценка символов -> токенов для структурированных логов: ~3.4 char/tok (калибровано на Qwen4).
    Подобрано так, чтобы получать ~512, ~4K, ~16K (и опционально ~28K) реальных токенов.
    """
    scenarios: list[dict[str, Any]] = []

    def add_cold_scenario(name: str, target_chars: int, n_runs: int) -> None:
        items = []
        for r in range(1, n_runs + 1):
            salt = f"{session_id}-{name}-run{r}"
            body = build_filler_block(target_chars, salt)
            messages = [
                {
                    "role": "system",
                    "content": f"[Session {salt}] You are a concise technical assistant. Answer directly in English.",
                },
                {
                    "role": "user",
                    "content": (
                        f"Read the diagnostic log below and write a structured technical summary "
                        f"covering architecture, routing stability, and potential failure modes "
                        f"(at least 100 words).\n\n{body}"
                    ),
                },
            ]
            items.append({"run": r, "phase": "cold", "messages": messages})
        scenarios.append({"name": name, "kind": "cold", "requests": items})

    # 1. Короткий холодный промпт (~512 токенов)
    add_cold_scenario("short_cold_~512t", target_chars=1500, n_runs=runs)

    # 2. Средний холодный промпт (~4K токенов)
    add_cold_scenario("medium_cold_~4k", target_chars=13800, n_runs=runs)

    if suite in ("standard", "full"):
        # 3. Длинный холодный промпт (~16K токенов)
        add_cold_scenario("long_cold_~16k", target_chars=55500, n_runs=max(2, runs - 1))

        # 4. Prefix cache тест (~16K общий системный/документный префикс: 1 cold + runs warm)
        shared_prefix = build_filler_block(55500, f"{session_id}-prefix-cache-16k")
        system_msg = (
            "You are a concise technical assistant analyzing a fixed telemetry archive.\n\n"
            + shared_prefix
        )
        questions = [
            "Question 0 (cold): Summarize the general health pattern of the router modules in 100+ words.",
            "Question 1 (warm): Which diagnostic fields appear in every entry and what do they monitor? Explain in 100+ words.",
            "Question 2 (warm): Propose an alerting strategy based on the latency and region fields in 100+ words.",
            "Question 3 (warm): Describe how to aggregate this telemetry archive into hourly rollups in 100+ words.",
            "Question 4 (warm): Suggest storage compression and retention policies for these diagnostic logs in 100+ words.",
        ]
        pc_items = []
        pc_items.append(
            {
                "run": 1,
                "phase": "cold",
                "messages": [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": questions[0]},
                ],
            }
        )
        for r in range(1, runs + 1):
            q = questions[min(r, len(questions) - 1)]
            pc_items.append(
                {
                    "run": r + 1,
                    "phase": "warm",
                    "messages": [
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": q},
                    ],
                }
            )
        scenarios.append({"name": "prefix_cache_~16k", "kind": "prefix_cache", "requests": pc_items})

    if suite == "full":
        # 5. Очень длинный холодный промпт (~28K токенов, безопасно внутри -c 32768)
        add_cold_scenario("long_cold_~28k", target_chars=96500, n_runs=2)

    return scenarios


def summarize_group(name: str, phase: str, recs: list[dict[str, Any]]) -> dict[str, Any]:
    pt_m, _ = mean_std([r["prompt_tokens"] for r in recs])
    ct_m, _ = mean_std([r["completion_tokens"] for r in recs])
    ttft_m, ttft_s = mean_std([r["ttft_ms"] for r in recs])
    pp_m, pp_s = mean_std([r["pp_eff_tps"] for r in recs])
    tg_m, tg_s = mean_std([r["tg_tps"] for r in recs])
    itl_m, itl_s = mean_std([r["itl_ms"] for r in recs])
    spp_m, spp_s = mean_std([r["server_pp_tps"] for r in recs])
    stg_m, stg_s = mean_std([r["server_tg_tps"] for r in recs])
    cache_m, _ = mean_std([r["server_cache_n"] for r in recs])
    return {
        "scenario": name,
        "phase": phase,
        "n": len(recs),
        "prompt_tokens_mean": round(pt_m) if pt_m is not None else None,
        "completion_tokens_mean": round(ct_m) if ct_m is not None else None,
        "ttft_ms_mean": ttft_m,
        "ttft_ms_std": ttft_s,
        "pp_eff_tps_mean": pp_m,
        "pp_eff_tps_std": pp_s,
        "tg_tps_mean": tg_m,
        "tg_tps_std": tg_s,
        "itl_ms_mean": itl_m,
        "itl_ms_std": itl_s,
        "server_pp_tps_mean": spp_m,
        "server_pp_tps_std": spp_s,
        "server_tg_tps_mean": stg_m,
        "server_tg_tps_std": stg_s,
        "server_cache_n_mean": round(cache_m) if cache_m is not None else None,
    }


def render_markdown(report: dict[str, Any]) -> str:
    lines: list[str] = []
    meta = report["meta"]
    lines.append(f"# HTTP API Benchmark Summary — {meta['engine_label']}")
    lines.append("")
    lines.append(f"- **Date:** `{meta['started_at']}`")
    lines.append(f"- **Endpoint:** `{meta['base_url']}`")
    lines.append(f"- **Model:** `{meta['model']}`")
    lines.append(f"- **Suite:** `{meta['suite']}` (`max_tokens={meta['max_tokens']}`, `temp={meta['temperature']}`, `disable_thinking={meta['disable_thinking']}`)")
    lines.append(f"- **Swap before:** `{report['system_before']['swap']}`")
    lines.append(f"- **Swap after:** `{report['system_after']['swap']}`")
    if report["system_after"].get("server_rss_mib") is not None:
        lines.append(
            f"- **Server RSS (before / after):** "
            f"`{report['system_before'].get('server_rss_mib')} MiB` / "
            f"`{report['system_after'].get('server_rss_mib')} MiB`"
        )
    lines.append("")
    lines.append(
        "| Сценарий | Фаза | N | Prompt tok | Gen tok | TTFT (ms) | Eff. pp (t/s) | Gen tg (t/s) | ITL (ms) | Server pp (t/s) | Server tg (t/s) | Cache tok |"
    )
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in report["summary"]:
        lines.append(
            "| {sc} | {ph} | {n} | {pt} | {ct} | {ttft} | {pp} | {tg} | {itl} | {spp} | {stg} | {cn} |".format(
                sc=row["scenario"],
                ph=row["phase"],
                n=row["n"],
                pt=row["prompt_tokens_mean"] if row["prompt_tokens_mean"] is not None else "—",
                ct=row["completion_tokens_mean"] if row["completion_tokens_mean"] is not None else "—",
                ttft=fmt_ms(row["ttft_ms_mean"], row["ttft_ms_std"]),
                pp=fmt_num(row["pp_eff_tps_mean"], row["pp_eff_tps_std"]),
                tg=fmt_num(row["tg_tps_mean"], row["tg_tps_std"]),
                itl=fmt_ms(row["itl_ms_mean"], row["itl_ms_std"]),
                spp=fmt_num(row["server_pp_tps_mean"], row["server_pp_tps_std"]),
                stg=fmt_num(row["server_tg_tps_mean"], row["server_tg_tps_std"]),
                cn=row["server_cache_n_mean"] if row["server_cache_n_mean"] is not None else "—",
            )
        )

    pc = report.get("prefix_cache_speedup")
    if pc:
        lines.append("")
        lines.append(
            f"**Prefix Cache Speedup (`{pc['scenario']}`):** "
            f"TTFT `{pc['cold_ttft_ms']:.1f} ms` → `{pc['warm_ttft_ms']:.1f} ms` "
            f"(**{pc['speedup_x']:.2f}x** быстрее)."
        )
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Offline HTTP API benchmark for local OpenAI-compatible LLM servers (127.0.0.1 only)."
    )
    parser.add_argument("--base-url", default="http://127.0.0.1:8080", help="Local server URL (loopback only)")
    parser.add_argument("--model", default="", help="Model ID (auto-detected via /v1/models if omitted)")
    parser.add_argument("--engine-label", default="local-server", help="Human-readable engine label for reports")
    parser.add_argument("--suite", choices=["quick", "standard", "full"], default="standard", help="Benchmark suite")
    parser.add_argument("--runs", type=int, default=3, help="Repetitions per scenario (default: 3)")
    parser.add_argument("--max-tokens", type=int, default=128, help="max_tokens per request (default: 128)")
    parser.add_argument("--temperature", type=float, default=0.0, help="Sampling temperature (default: 0.0)")
    parser.add_argument("--no-include-usage", action="store_true", help="Omit stream_options.include_usage")
    parser.add_argument("--disable-thinking", action="store_true", help="Send chat_template_kwargs.enable_thinking=false")
    parser.add_argument("--skip-warmup", action="store_true", help="Skip 1-request warmup before benchmark")
    parser.add_argument("--server-pid", type=int, default=None, help="Optional server PID to capture RSS and lsof")
    parser.add_argument("--out-dir", default="", help="Directory to save JSON, JSONL, MD, and server snapshots")
    args = parser.parse_args()

    parsed_url = ensure_loopback(args.base_url)
    model = args.model or detect_model(args.base_url)
    session_id = dt.datetime.now().strftime("%Y%m%d-%H%M%S")

    out_dir = Path(args.out_dir) if args.out_dir else None
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    sys_before = get_system_snapshot(args.server_pid)
    metrics_status_before, metrics_before = http_get_text(f"{args.base_url.rstrip('/')}/metrics", timeout=5.0)

    print(f"[bench] endpoint={args.base_url} model={model} suite={args.suite} runs={args.runs}", flush=True)
    print(f"[bench] swap before: {sys_before['swap']}", flush=True)

    # Короткий прогрев (1 запрос, не попадает в статистику)
    if not args.skip_warmup:
        warm_payload = make_payload(
            model=model,
            messages=[{"role": "user", "content": "Reply with OK."}],
            max_tokens=16,
            temperature=0.0,
            include_usage=not args.no_include_usage,
            disable_thinking=args.disable_thinking,
        )
        warm_res = stream_chat_completion(parsed_url, warm_payload)
        print(
            f"[warmup] tok={warm_res['prompt_tokens']}/{warm_res['completion_tokens']} "
            f"ttft={warm_res['ttft_ms']}ms tg={warm_res['tg_tps']} t/s",
            flush=True,
        )

    scenarios = build_scenarios(args.suite, args.runs, args.max_tokens, session_id)
    all_runs: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    prefix_cache_speedup: dict[str, Any] | None = None

    jsonl_fh = (out_dir / "http-bench-runs.jsonl").open("w", encoding="utf-8") if out_dir else None
    try:
        for sc in scenarios:
            sc_name = sc["name"]
            by_phase: dict[str, list[dict[str, Any]]] = {}
            for req_item in sc["requests"]:
                phase = req_item["phase"]
                payload = make_payload(
                    model=model,
                    messages=req_item["messages"],
                    max_tokens=args.max_tokens,
                    temperature=args.temperature,
                    include_usage=not args.no_include_usage,
                    disable_thinking=args.disable_thinking,
                )
                res = stream_chat_completion(parsed_url, payload)
                record = {
                    "scenario": sc_name,
                    "phase": phase,
                    "run": req_item["run"],
                    **res,
                }
                all_runs.append(record)
                by_phase.setdefault(phase, []).append(record)
                if jsonl_fh:
                    jsonl_fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                    jsonl_fh.flush()
                print(
                    f"[{sc_name:18s} | {phase:4s} #{req_item['run']}] "
                    f"prompt={res['prompt_tokens']} gen={res['completion_tokens']} | "
                    f"TTFT={res['ttft_ms']}ms | eff_pp={res['pp_eff_tps']} t/s | "
                    f"tg={res['tg_tps']} t/s | ITL={res['itl_ms']}ms | "
                    f"cache_n={res['server_cache_n']}",
                    flush=True,
                )

            for phase in ("cold", "warm"):
                if phase in by_phase:
                    summary_rows.append(summarize_group(sc_name, phase, by_phase[phase]))

            if sc["kind"] == "prefix_cache" and "cold" in by_phase and "warm" in by_phase:
                cold_ttft = by_phase["cold"][0]["ttft_ms"]
                warm_ttft, _ = mean_std([r["ttft_ms"] for r in by_phase["warm"]])
                if cold_ttft and warm_ttft and warm_ttft > 0:
                    prefix_cache_speedup = {
                        "scenario": sc_name,
                        "cold_ttft_ms": cold_ttft,
                        "warm_ttft_ms": warm_ttft,
                        "speedup_x": round(cold_ttft / warm_ttft, 2),
                    }
    finally:
        if jsonl_fh:
            jsonl_fh.close()

    sys_after = get_system_snapshot(args.server_pid)
    metrics_status_after, metrics_after = http_get_text(f"{args.base_url.rstrip('/')}/metrics", timeout=5.0)

    report = {
        "meta": {
            "started_at": sys_before["timestamp"],
            "finished_at": sys_after["timestamp"],
            "engine_label": args.engine_label,
            "base_url": args.base_url,
            "model": model,
            "suite": args.suite,
            "runs": args.runs,
            "max_tokens": args.max_tokens,
            "temperature": args.temperature,
            "disable_thinking": args.disable_thinking,
            "metrics_endpoint_available": metrics_status_after == 200,
        },
        "system_before": sys_before,
        "system_after": sys_after,
        "summary": summary_rows,
        "prefix_cache_speedup": prefix_cache_speedup,
        "runs": all_runs,
    }

    md = render_markdown(report)
    print("\n" + md, flush=True)

    if out_dir:
        (out_dir / "http-bench-results.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (out_dir / "http-bench-summary.md").write_text(md, encoding="utf-8")
        if metrics_status_after == 200:
            (out_dir / "server-metrics.txt").write_text(
                f"=== BEFORE (status={metrics_status_before}) ===\n{metrics_before}\n\n"
                f"=== AFTER (status={metrics_status_after}) ===\n{metrics_after}\n",
                encoding="utf-8",
            )
        if args.server_pid is not None:
            (out_dir / "server-lsof.txt").write_text(
                f"=== BEFORE ===\n{sys_before.get('server_lsof', '')}\n\n"
                f"=== AFTER ===\n{sys_after.get('server_lsof', '')}\n",
                encoding="utf-8",
            )
        print(f"[bench] artifacts saved to: {out_dir}", flush=True)

    return 0


if __name__ == "__main__":
    sys.exit(main())
