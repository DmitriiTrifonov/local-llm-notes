# Evaluation: `ezh` `shared MCP` Read-Only Planning Benchmark (Run 1)

- **Date:** 2027-01-01
- **Target repo:** `$HOME/Developer/ezh` @ `38c1fe4` (`v0.3.13`)
- **Mode:** strict read-only (`pi --no-mcp --tools read,grep,find,ls`) — **all 4 runs had `has_diff = false`**.
- **Prompt:** [ezh-plan-shared-mcp-prompt.md](../../../configs/ezh-plan-shared-mcp-prompt.md)
- **Manifest:** [ezh-matrix-plan-shared-mcp.json](../../../configs/ezh-matrix-plan-shared-mcp.json)
- **Rubric:** [rubric.md](./rubric.md)

> [!WARNING]
> **Critical Run 1 finding — none of the 4 plans finished completely.**
> - All 3 `Qwen4` runs hit **`max_tokens = 8192`** from `~/.pi/agent/models.json` (`"maxTokens": 8192`), which is shared by `thinking` + final Markdown answer on a single planning turn:
>   - `strata`: `[strata] done: 8192 tokens in 122 s (67.3 tok/s) (length, cancel=False)`
>   - `qwen4-budget`: `eval time = 157898.59 ms / 8192 tokens (51.88 t/s)` (`--reasoning-budget 6144` left ~2K tokens for the spec)
> - **`ezh` + `pi` RPC masked `finish_reason: "length"` as `last_stop: "end_turn"`** (telemetry bug to fix alongside `compactions: 0`).
> - **`muse-q4-high`** hit the **`1800s` timeout** while `DFlash-2` dropped to **`10.1–10.4 t/s`** (`n_gen = 5889` cancelled at `30:04`).

## Quantitative Summary

| Config | State | Wall (s) | In tok | Out tok | Thought tok | Cached read | Plan chars | Truncation / Stop | Swap Δ (MB) | `diff` |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| `strata-128k-low-pi-rpc` | `idle` | **227.7** (`3m 48s`) | 76 695 | 13 027 | 8 005 | 887 723 | 6 736 | `length @ 8192` (§3.3) | +1 156.8 | `False` |
| `strata-128k-pi-rpc` | `idle` | 229.4 (`3m 49s`) | **50 414** | 14 920 | 8 587 | 741 637 | 6 485 | `length @ 8192` (§1.3) | -8.0 | `False` |
| `qwen4-ud35-128k-budget-pi-rpc` | `idle` | 868.6 (`14m 29s`) | 132 076 | 29 052 | 0* | **2 094 669** | **10 750** | `length @ 8192` (§1.4) | -16.0 | `False` |
| `muse-q4-high-pi-rpc` | `timeout` | 1 800.5 (`30m 00s`) | 93 684 | 4 565 | 0* | 273 457 | 8 101 | cancelled `n_gen=5889` @ `10.4 t/s` (§2) | -40.0 | `False` |

\*`result.json` reported `thought_tokens: 0` for `llama-server` configs even though `thinking` consumed tokens inside the single `8192`-token turn.

## Qualitative Comparison of Truncated Drafts

Because all 4 outputs were cut off before **Subtasks**, **Test plan**, and **Open design questions**, we do **not** crown a final 10-point winner for `ezh/docs/tasks/` yet. On the completed opening sections (Repo Grounding & Schema Design):

1. **`qwen4-ud35-128k-budget-pi-rpc` (strongest draft so far):**
   - Deepest repository reading (`2.09M` cached read vs `0.74–0.89M`), accurate line-level citations across `config.go`, `spannercg.go`, `acp.go`, `client.go`, `agents.go`, `proto.go`, `core/agent.go`, `cmd/ezh/agent.go`, `task/runner.go`, `mcp/bridge.go`, `go.mod`, `Makefile`.
   - Cleanest schema details: `${VAR:-default}` expansion, secret-key regex on project layer only, duplicate-within-level vs cross-level merge, empty-profile typo guard, `EZH_MCP_PROFILE` precedence.
   - Trade-off: `3.8×` slower than `Strata` (`14m 29s` vs `3m 49s`).
2. **`strata-128k-pi-rpc` (best speed-to-grounding ratio):**
   - Finished in `3m 49s` (`-8.0 MB` swap), accurate line citations, cleanly spotted `expandDebugPath` precedent, `rpc.Middleware`, `s.journal.Append`, and deterministic 6-step `SelectMCPServers` order.
   - Cut off earlier than `qwen4-budget` (`6.5K` vs `10.8K` chars) because thinking was uncapped inside the `8192`-token ceiling.
3. **`strata-128k-low-pi-rpc`:**
   - Fastest (`3m 48s`), explicitly called out the real `acp.MCPServer` **no `cwd` field** wire constraint and `internal/pirpc` having no MCP surface.
   - Note: `+1 156.8 MB` swap delta (first cold load of `Strata` after idle).
4. **`muse-q4-high-pi-rpc` (incomplete due to timeout):**
   - Solid architectural ideas (`env_passthrough` instead of storing secrets, honest note that Stage 1 `offline` is declarative filtering only, not egress enforcement).
   - Unusable for single-turn long-context planning at `high` effort on 48 GB because `DFlash-2` drops to `~10 t/s` (`30m` timeout at `5 889` tokens).

## How to Run a Complete Round 2 (Actionable Fix)

1. Raise `"maxTokens"` in `~/.pi/agent/models.json` from `8192` to **`24576`–`32768`** (or add a dedicated planning profile) so `thinking` + full spec fit in one turn.
2. For `qwen4-budget`, keep `--reasoning-budget 4096`–`6144` so the model reserves enough output tokens for the actual spec.
3. Alternatively, allow writing the plan into a single untracked file (e.g. `.plan-shared-mcp.md`) in multiple tool calls instead of a single giant final message.
4. Fix `ezh` / `pi` RPC stop-reason propagation so backend `length` is not reported as `end_turn`.
