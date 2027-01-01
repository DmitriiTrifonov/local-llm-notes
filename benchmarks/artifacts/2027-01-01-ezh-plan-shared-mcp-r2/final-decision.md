# Final Decision: `ezh` `shared MCP` Planning Benchmark (Run 2)

- **Date:** 2027-01-01
- **Target repo:** `$HOME/Developer/ezh` @ `38c1fe4` (`v0.3.13`)
- **Mode:** strict read-only (`pi --no-mcp --tools read,grep,find,ls`), `maxTokens = 24576` in `~/.pi/agent/models.json`
- **All 3 plans stopped naturally (`stop`), `has_diff = false`.** (`muse-q4-high` skipped after Run 1 timeout at `10.1–10.4 t/s`.)

## Blind Judge Mapping & Scores

| Label | Config | Judge 1 (Arch) | Judge 2 (Subtasks) | Judge 3 (Safety) | **Avg (/10)** | Wall (s) | In / Out (thought) | Cached | Compactions* | Swap Δ (MB) |
| :---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **A** | **`strata-128k-pi-rpc`** | **9.35** | **9.10** | 9.10 | **9.18 (#1)** | **483.7** | **69.1K** / 32.0K (20.6K) | **1.55M** | **0** | +156.6 |
| **C** | `qwen4-ud35-128k-budget-pi-rpc` | 8.95 | 8.80 | **9.20** | 8.98 (#2) | 763.4 | 104.2K / 25.6K (0†) | 1.42M | 1 | **+0.0** |
| **B** | `strata-128k-low-pi-rpc` | 9.05 | 8.60 | 8.90 | 8.85 (#3) | 484.3 | 91.0K / 24.9K (15.6K) | 859.3K | 1 | -8.0 |

\*Actual compactions from `transcript.txt` (`result.json` still reports `0` for all 3 — known telemetry bug).
†`result.json` reports `thought_tokens: 0` for `llama-server` configs.

## Winner for `ezh/docs/tasks/24-shared-mcp.md`

**`strata-128k-pi-rpc` (`Plan A`, `9.18/10`, `8m 04s`, 2–1 across judges: #1 Architecture, #1 Subtasks, #2 Safety by 0.1).**

- Best architecture & wire grounding: `snake_case` `json:"mcp_profile,omitempty"` matching `internal/proto/proto.go`, verifies `createWorktree` → `agentMCPServers()` order, keeps `ResolveSpannerCG` untouched for clean parallel PRs, avoids dead `--mcp-profile` plumbing in `pirpc.go`.
- Best secret-rendering posture: expands `$VAR`/`${VAR}` **in memory only** for ACP wire values while keeping `ezh mcp config` snippets **raw/unexpanded** (no secret leakage into shell output/history).
- Also the **fastest** (`483.7s` vs `763.4s` for `qwen4-budget`, `1.58×` faster) and the **only config with `0` compactions**.

> **Note:** `qwen4-ud35-128k-budget-pi-rpc` (`Plan C`, `8.98/10`) won Judge 3 (Safety) with stronger fail-closed project-file rules (rejecting literal secrets and `[mcp] offline` in `.ezh.toml`, rejecting unset `${VAR}`, defaulting `network = "remote"`).

## 3 Follow-Up Fixes Before Committing `Plan A` to `ezh/docs/tasks/`

1. **Fix `ResolvedServer` Go signature typo in S1.1:** change `Command, Env map[string]string` → `Command []string; Env map[string]string`, and clarify that `ezh mcp config` calls a non-expanding mode so raw `$VAR` and `{workspace}` stay untouched in snippets.
2. **Borrow Plan C's `.ezh.toml` fail-closed rules:** decide whether `LoadProject` should reject literal secret values (requiring `$VAR`/`${VAR}`), and explicitly forbid project `.ezh.toml` from weakening global `offline = true`.
3. **Minor PR polish:** split `S1.1` into `S1.1a` (schema/merge/validation) + `S1.1b` (profiles/offline/`$VAR`/`{workspace}`) for smaller reviews, and reference `make test-pure` directly from `Makefile`.

## Files

- Winning plan: [plan-A.md](./judge-pack/plan-A.md) (`strata-128k-pi-rpc`)
- Runner-up: [plan-C.md](./judge-pack/plan-C.md) (`qwen4-ud35-128k-budget-pi-rpc`)
- Third: [plan-B.md](./judge-pack/plan-B.md) (`strata-128k-low-pi-rpc`)
- Mapping: [mapping.json](./judge-pack/mapping.json)
- Rubric: [rubric.md](../2027-01-01-ezh-plan-shared-mcp/rubric.md)
