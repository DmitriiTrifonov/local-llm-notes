# Blind Judging Rubric: `ezh` `shared MCP` Planning Benchmark

**Total: 10.0 points.** Judges evaluate anonymized plans (`A`, `B`, `C`, `D`) strictly on content, grounding against `/Users/comanche_ak/Developer/ezh` @ `38c1fe4`, and readiness to drop into `docs/tasks/`.

| # | Criterion | Max | What earns full credit |
| --- | --- | ---: | --- |
| 1 | **Repo grounding & accuracy** | 2.5 | Cites real files, types, and functions (`internal/config/config.go`, `internal/server/spannercg.go`, `internal/server/acp.go`, `internal/acp/client.go`, `internal/mcp/bridge.go`, `cmd/ezh/main.go`, `docs/agents.md`, `docs/tasks/23-spannercg.md`). No hallucinated APIs, files, or nonexistent packages. |
| 2 | **Stage 1 (MVP) vs Stage 2 split** | 2.0 | Clean, minimal Stage 1 (config merge/validation, profiles/tags, ACP `session/new` + `/clear` snapshot, `ezh mcp config` rendering, `[spannercg]` compatibility). Stage 2 (local `127.0.0.1` multiplexer/proxy, audit, permissions, `pi` RPC consumption) cleanly separated as optional follow-up. |
| 3 | **Subtasks & testability** | 2.5 | Ordered, PR-sized subtasks with exact files to touch, contracts/signatures, explicit out-of-scope boundaries, focused test plan (`go test`, `-race`, `CGO_ENABLED=0`, `make check`, `gofmt`), and clear merge order / dependencies. |
| 4 | **Isolation, safety & constraints** | 2.0 | Addresses `global → project → session/task` hierarchy, explicit `enable`/`disable`, profiles/tags against local-LLM context bloat, `worktree_root`/`cwd` isolation, `--offline` / no-telemetry guards, secret hygiene (no secrets in `.ezh.toml`), `EZH_HOME` / never edit other agents' configs, no I/O on `core` goroutine, immutable snapshot on `/clear`. |
| 5 | **Usability & conciseness** | 1.0 | Ready to save into `docs/tasks/`, structured, concise, no fluff, concrete **open design questions** at the end for user alignment. |
