#!/usr/bin/env python3
"""Генерация сводных Markdown-таблиц из JSON-артефактов (stdlib only).

Собирает:
1. Таблицу энергопотребления GPU и температур (`2026-12-22-power-telemetry`).
2. Сводную таблицу `Agent Suite v1` по всем найденным прогонам.
3. Оценку `GPU J per successful task` (prefill + decode из отдельных прогонов
   `bench-power-telemetry.py` × токены из `Agent Suite v1`).

Запуск:
    python3 configs/build-summary-tables.py
    python3 configs/build-summary-tables.py --out benchmarks/generated-summary.md
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
POWER_DIR = REPO_ROOT / "benchmarks" / "artifacts" / "2026-12-22-power-telemetry"

# Явное соответствие (путь к agent summary.json относительно artifacts/) -> ключ в power-telemetry
AGENT_TO_POWER: dict[str, str] = {
    "2026-12-21-agent-benchmarks-opencode-pi/llama-pi/summary.json": "qwen4-llama",
    "2026-12-21-agent-benchmarks-opencode-pi/llama-opencode/summary.json": "qwen4-llama",
    "2026-12-21-agent-benchmarks-opencode-pi/strata-pi/summary.json": "qwen4-strata",
    "2026-12-21-agent-benchmarks-opencode-pi/strata-opencode/summary.json": "qwen4-strata",
    "2026-12-21-agent-benchmarks-opencode-pi/mlx-pi/summary.json": "qwen4-mlx",
    "2026-12-21-agent-benchmarks-opencode-pi/mlx-opencode/summary.json": "qwen4-mlx",
    "2026-12-25-mlx-opencode-prompt-cache/cache-1/summary.json": "qwen4-mlx",
    "2026-12-25-mlx-opencode-prompt-cache/cache-2/summary.json": "qwen4-mlx",
    "2026-12-21-muse-glimmer-1.5-30b/agent-pi-ud-q6kxl-dflash/summary.json": "muse-q6-dflash2",
    "2026-12-21-muse-glimmer-1.5-30b/agent-opencode-ud-q6kxl-dflash/summary.json": "muse-q6-dflash2",
    "2026-12-22-model-pool/gemma-4-26b-a4b-ud-q4kxl-mtp/agent-pi/summary.json": "gemma4-26b-mtp",
    "2026-12-22-model-pool/gemma-4-31b-ud-q4kxl-mtp/agent-pi/summary.json": "gemma4-31b-mtp",
    "2026-12-22-strata-gyro-s/agent-pi/summary.json": "gyro-s-strata",
}


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def fmt(val: Any, digits: int = 2) -> str:
    if val is None:
        return "—"
    if isinstance(val, float):
        return f"{val:.{digits}f}"
    return str(val)


def short_model(model: str) -> str:
    if "/" in model and model.endswith(".gguf"):
        return Path(model).name
    return model


def load_power_runs() -> dict[str, dict[str, Any]]:
    runs: dict[str, dict[str, Any]] = {}
    if not POWER_DIR.exists():
        return runs
    for path in sorted(POWER_DIR.glob("*/summary.json")):
        runs[path.parent.name] = load_json(path)
    return runs


def discover_agent_runs() -> list[tuple[str, dict[str, Any]]]:
    artifacts_dir = REPO_ROOT / "benchmarks" / "artifacts"
    runs: list[tuple[str, dict[str, Any]]] = []
    for path in sorted(artifacts_dir.rglob("summary.json")):
        data = load_json(path)
        if "tasks_total" in data and "results" in data and "harness" in data:
            rel = path.relative_to(artifacts_dir).as_posix()
            runs.append((rel, data))
    return runs


def render_power_table(power_runs: dict[str, dict[str, Any]]) -> str:
    lines = [
        "## 1. Энергия GPU и температура (`bench-power-telemetry.py`)",
        "",
        "| Ключ | Связка | Decode `tg` (t/s) | GPU `J/tok` | `tok/s/W` | Prefill `pp` (t/s) | GPU `J/1K` | Die max °C (dec/pref) | Swap Δ MB |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    ordered = sorted(
        power_runs.items(),
        key=lambda kv: kv[1].get("decode", {}).get("j_per_tok") or 999.0,
    )
    for key, data in ordered:
        dec = data.get("decode", {})
        pre = data.get("prefill", {})
        label = data.get("engine_label", key)
        die_dec = fmt(dec.get("die_max_c"), 1)
        die_pre = fmt(pre.get("die_max_c"), 1)
        lines.append(
            f"| `{key}` | {label} | {fmt(dec.get('tg_tps_avg'), 1)} "
            f"| {fmt(dec.get('j_per_tok'), 3)} | {fmt(dec.get('tok_s_per_w'), 2)} "
            f"| {fmt(pre.get('pp_tps_avg'), 1)} | {fmt(pre.get('j_per_1k_tok'), 2)} "
            f"| {die_dec} / {die_pre} | {fmt(data.get('swap_delta_mb'), 1)} |"
        )
    return "\n".join(lines)


def render_agent_table(
    agent_runs: list[tuple[str, dict[str, Any]]],
    power_runs: dict[str, dict[str, Any]],
) -> str:
    lines = [
        "## 2. `Agent Suite v1` + оценка `GPU J per successful task`",
        "",
        "> Оценка `GPU J` считается как `tokens_in * (J/1K / 1000) + tokens_out * J/tok` по отдельным замерам",
        "> `bench-power-telemetry.py` (строго GPU-домен без CPU/DRAM/ANE и без пересчёта `cache_read`).",
        "> Используйте как ориентир для сравнения эффективности стеков, а не как прямой ваттметр сессии.",
        "",
        "| Модель | Бекенд | Харнесс | Pass | Wall-clock | Tools / Err | `in / out` tok | Cache % | Max swap Δ | Est. GPU J (total) | Est. GPU J / pass |",
        "| --- | --- | --- | :---: | ---: | :---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for rel, data in agent_runs:
        results = data.get("results", [])
        tok_in = int(data.get("total_tokens_in", 0))
        tok_out = int(data.get("total_tokens_out", 0))
        tok_cached = int(data.get("total_tokens_cached", 0))
        denom = tok_in + tok_cached
        cache_pct = f"{(tok_cached / denom * 100.0):.1f}%" if denom > 0 else "—"
        max_swap_d = max((float(r.get("swap_delta_mb", 0.0)) for r in results), default=0.0)
        passed = int(data.get("tasks_passed", 0))
        total = int(data.get("tasks_total", 0))

        est_total_j_str = "—"
        est_per_pass_str = "—"
        power_key = AGENT_TO_POWER.get(rel)
        if power_key and power_key in power_runs:
            pdata = power_runs[power_key]
            j_per_tok = pdata.get("decode", {}).get("j_per_tok")
            j_per_1k = pdata.get("prefill", {}).get("j_per_1k_tok")
            if j_per_tok is not None and j_per_1k is not None:
                est_total_j = tok_out * float(j_per_tok) + tok_in * (float(j_per_1k) / 1000.0)
                est_total_j_str = f"{est_total_j:.0f}"
                if passed > 0:
                    est_per_pass_str = f"{(est_total_j / passed):.0f}"

        lines.append(
            f"| `{short_model(str(data.get('model', '—')))}` | `{data.get('backend', '—')}` | `{data.get('harness', '—')}` "
            f"| {passed}/{total} | {fmt(data.get('total_wall_s'), 2)}s "
            f"| {data.get('total_tool_calls', 0)} / {data.get('total_tool_errors', 0)} "
            f"| {tok_in} / {tok_out} | {cache_pct} | {max_swap_d:.1f} MB "
            f"| {est_total_j_str} | {est_per_pass_str} |"
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description="Сводные таблицы из JSON-артефактов")
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Путь к выходному .md файлу (по умолчанию stdout)",
    )
    args = parser.parse_args()

    power_runs = load_power_runs()
    agent_runs = discover_agent_runs()

    parts = [
        "# Автосводка из JSON-артефактов",
        "",
        f"Найдено: `{len(power_runs)}` прогонов `power-telemetry`, `{len(agent_runs)}` прогонов `Agent Suite v1`.",
        "",
        render_power_table(power_runs),
        "",
        render_agent_table(agent_runs, power_runs),
        "",
    ]
    content = "\n".join(parts)

    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(content, encoding="utf-8")
        print(f"Saved: {args.out}")
    else:
        print(content, end="")


if __name__ == "__main__":
    main()
