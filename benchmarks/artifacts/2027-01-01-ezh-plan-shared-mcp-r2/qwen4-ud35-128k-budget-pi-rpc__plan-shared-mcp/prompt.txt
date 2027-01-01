You are working in **strict read-only planning mode** (do NOT edit or create any files; return your full architectural plan and subtask breakdown directly in your final response).

## Task: Architectural Plan & Subtask Breakdown for `shared MCP` in `ezh`

Design a concrete, implementation-ready plan for a **unified `shared MCP` subsystem** in `ezh`, allowing parallel agents (ACP, external/PTY, and future RPC support) to share a single declarative set of MCP servers.

First inspect the real repository (read `AGENTS.md`, `docs/ARCHITECTURE.md` relevant sections, `docs/agents.md`, `docs/tasks/23-spannercg.md`, `docs/tasks/09-mcp-core-api-parity.md`, `internal/config/config.go`, `internal/server/spannercg.go`, `internal/server/acp.go`, `internal/acp/client.go`, `internal/mcp/bridge.go`, and `cmd/ezh/main.go`). Cite only real files, types, and functions you actually read.

### Requirements to cover

1. **Configuration hierarchy & schema** (`global → project → session/task`):
   - How servers are declared in `config.toml` (`EZH_HOME`), `.ezh.toml` (project), and per-session/per-task overrides.
   - Explicit `enable`/`disable` semantics and backwards compatibility / migration from existing `[spannercg]`.
   - **Profiles / tags** so local LLMs are not hit with prompt/context bloat from unnecessary MCP tool schemas.
   - Env merging, secret hygiene (no secrets committed to `.ezh.toml`), deterministic ordering, and validation rules.
2. **Isolation & safety guards**:
   - `worktree_root` / `cwd` isolation for parallel agents running in separate git worktrees.
   - Strict `--offline` / network-deny guards (no unapproved outbound calls, no telemetry).
   - Hard repo rules: never write outside `EZH_HOME`, never edit other agents' config files (snippet printing only via `ezh mcp config`), no I/O on the `core` goroutine, immutable snapshot on `/clear`.
3. **Clear split between Stage 1 (MVP) and Stage 2**:
   - **Stage 1 (MVP):** unified config merge, validation, profile/tag filtering, ACP `session/new` `mcpServers` + `/clear` snapshot, and `ezh mcp config` rendering (including backwards compatibility for `--server ezh|spannercg|all`).
   - **Stage 2 (optional later):** local `127.0.0.1` MCP multiplexer/proxy with request auditing, permission gating, lifecycle/health management, and note on how `pi` RPC could consume it.
4. **Independent, testable subtasks**:
   - Break Stage 1 (and high-level Stage 2 stubs) into ordered, PR-sized subtasks.
   - For each subtask give: exact files to touch, contract/API surface, explicit boundaries (what is out of scope), test plan (`go test` / `-race` / `CGO_ENABLED=0`), and merge order / dependencies.
5. **Key risks & pitfalls**:
   - Worktree/cwd mismatch, context bloat on 35B local models, parallel session startup races, TOML validation regressions, secret leakage, and migration edges.

### Output format

Write a structured Markdown spec ready to save into `docs/tasks/` (use English, matching `docs/tasks/*.md`). Be concise, concrete, and avoid fluff or invented symbols. Include a short section at the end listing any **open design questions** requiring user decision before implementation.
