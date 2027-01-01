## Goal

Replace the single-purpose `[spannercg]` passthrough with one declarative `shared MCP` subsystem: a set of named MCP servers declared in `config.toml` / `.ezh.toml`, merged deterministically across **global → project → session/task**, filterable by **profiles/tags** (so small local models are not flooded with tool schemas), and passed to every agent kind the same way SpannerCG is passed today — via ACP `session/new` `mcpServers` for ACP agents, and via `ezh mcp config` snippets for PTY/external agents. ezh never launches these servers itself in Stage 1 and never edits another agent's configuration.

## Current state (verified)

- `config.SpannerCG` (`internal/config/config.go`): `Enabled *bool`, `Command []string`, `Env map[string]string`, `Tools string`; `IsEnabled()`, `MCPCommand()` (default `["spannercg", "serve", "--mcp"]`, copy-isolated), `MCPEnv()` (injects `SPANNERCG_MCP_TOOLS` unless `env` already has it), `ResolveSpannerCG(global, project)` (project `enabled`/`command`/non-empty `tools` win; `env` maps merge, project keys win), `validateSpannerCG` (empty `command[0]`, blank `env` keys). Both `Config` and `Project` carry a `SpannerCG` field; `Load`/`LoadProject` use `DisallowUnknownFields`.
- `server.agentMCPServers()` (`internal/server/spannercg.go`) resolves `s.opts.SpannerCG` + `s.project.SpannerCG` and returns exactly one `acp.MCPServer{Name: "spannercg", ...}` with `env` sorted by name.
- `startACPAgent` (`internal/server/acp.go`) calls it once, stores the result immutably on `acpAgent.mcpServers`, passes it to `acp.Session.NewSessionDetailed(ctx, dir, mcpServers...)` (cwd = agent dir, the worktree when `--worktree` is used), and `clearSession` re-applies the stored snapshot on `/clear` without touching config. Runs off the core goroutine (RPC handler in `internal/server/agents.go` / drained `:agent` requests).
- `acp.MCPServer`/`acp.MCPEnvVar` (`internal/acp/client.go`) serialize as `{name, command, args, env}`; `NewSessionDetailed` normalizes nil `args`/`env` to `[]` and never emits `type`.
- Pi RPC agents (`startRPCAgent`, `internal/server/pirpc.go`) receive no MCP servers; the Pi JSONL protocol (`docs/pi-rpc.md`) has no `mcpServers` parameter — RPC consumption is Stage 2.
- `ezh mcp config` (`cmd/ezh/main.go`, `mcpConfigCmd`): `--server ezh|spannercg|all`, `--client antigravity|agy`; `--server ezh` output must stay byte-identical; `--server spannercg` prints the entry even when disabled and works without a session; `--server all` adds `spannercg` only when enabled.
- Worktrees: `Session.createWorktree`/`worktreeDir` (`internal/server/agents.go`) keep worktrees under `Paths.State/worktrees/<session>/` with traversal guards.
- No `--offline` concept exists anywhere in the repo yet; ezh makes no MCP-related network calls and has no telemetry.
- Tests to keep green and extend: `internal/config/spannercg_test.go`, `internal/server/spannercg_test.go` (fake ACP agent records `session/new` params via `EZH_TEST_ACP_MCP_FILE`, helper `TestACPServerHelperProcess` in `acp_test.go`), `cmd/ezh/main_test.go` (`TestMCPConfigSpannerCGAndAll`, byte-exact default snippet).

## 1. Configuration schema & hierarchy

### 1.1 New `[mcp]` section (both `config.toml` and `.ezh.toml`)

```toml
[mcp]
profile = "small"     # optional default profile name (optional)
offline = false       # config.toml ONLY — machine safety switch, never read from .ezh.toml

[mcp.profiles.small]
tags = ["db", "search"]

[mcp.servers.spannercg]
enabled = true                      # *bool tri-state: unset / true / false
command = ["spannercg", "serve", "--mcp"]   # full argv; [0] = binary (same convention as [spannercg])
env = { PATH = "/opt/homebrew/opt/node@22/bin:/usr/bin:/bin" }
tags = ["db"]
network = "local"                   # "local" | "remote"; default "remote"
```

Go types in a new `internal/config/mcp.go` (style mirrors `SpannerCG`):

```go
type MCPCfg struct {
    Profile  string                  `toml:"profile"`
    Offline  *bool                   `toml:"offline"`
    Profiles map[string]MCPProfile   `toml:"profiles"`
    Servers  map[string]MCPServerCfg `toml:"servers"`
}
type MCPProfile struct{ Tags []string `toml:"tags"` }
type MCPServerCfg struct {
    Enabled *bool             `toml:"enabled"`
    Command []string          `toml:"command"`
    Env     map[string]string `toml:"env"`
    Tags    []string          `toml:"tags"`
    Network string            `toml:"network"`
}
```

`Config.MCP MCPCfg` and `Project.MCP MCPCfg` are added next to the existing `SpannerCG` fields; `[spannercg]` keeps parsing unchanged (see 1.3).

### 1.2 Merge & selection — `ResolveMCPServers`

```go
type MCPSel struct {
    Profile         string // "" = no profile; wins over config profile
    Offline         bool
    IncludeDisabled bool   // true only for `ezh mcp config` rendering
}
type ResolvedMCPServer struct {
    Name    string
    Command []string          // non-empty argv
    Env     map[string]string // expanded, copy-isolated
    Tags    []string
    Network string            // "local" | "remote"
}
func ResolveMCPServers(global, project MCPCfg, sel MCPSel, getenv func(string) string) ([]ResolvedMCPServer, error)
```

Rules, in order:

1. **Synthesize SpannerCG**: if `global.Servers["spannercg"]` is absent, build it from `[spannercg]` (`Enabled`, `Command`, `Env`, `Tools` → `SPANNERCG_MCP_TOOLS` via the same precedence as `MCPEnv()`; `Tags` empty, `Network` `"remote"`). If a `[mcp.servers.spannercg]` entry **exists, it replaces the synthesized one entirely** (no cross-section field mixing — one clean migration rule; see open question Q1).
2. **Project over global per server**: `enabled` — project wins when non-nil; `command` — project wins when non-empty; `env` — maps merge, project keys win; `tags` — project wins when non-empty; `network` — project wins when non-empty. Same shape as `ResolveSpannerCG`, applied per name.
3. **Profiles merge by name** (project profile overlays global profile; non-empty `tags` win).
4. **Profile filter**: if the effective profile (per-agent override → project `[mcp].profile` → global `[mcp].profile`) is non-empty, it must exist in the merged profiles (else hard error naming the profile); a server is included iff its `tags` intersect the profile's `tags`. **Untagged servers are excluded when a profile is active** — this is the context-bloat guard for small local models.
5. **Offline filter**: when `sel.Offline`, drop every server whose `Network != "local"`.
6. **Enabled filter**: drop `!Enabled` unless `sel.IncludeDisabled`.
7. **Determinism**: result sorted by `Name`; no map iteration ever reaches output.
8. **Secret hygiene**: `env` values support `${VAR}` expansion from the ezh process environment (`getenv`), expanded at resolve time, never persisted or logged. In **project** files (`.ezh.toml`), literal env values are a validation error — the message points at `${VAR}`. Literal values remain allowed in the machine-local `config.toml`. An unset `${VAR}` is a hard error naming the variable and server (fail closed; do not pass a half-configured server).

### 1.3 Enable/disable & backwards compatibility

- `enabled` stays the single tri-state knob (`*bool`, default off), exactly like `SpannerCG.IsEnabled()` today: project `.ezh.toml` may set `enabled = false` to kill a globally enabled server.
- `[spannercg]` remains valid in both files forever (no hard deprecation in Stage 1). `ResolveSpannerCG` is kept as-is for the byte-compat `--server spannercg` path and existing tests; `ResolveMCPServers` internally reuses the same precedence for the synthesized entry.
- When both sections define `spannercg`: the `[mcp.servers.spannercg]` entry wins entirely (rule 1 above). Documented in `docs/agents.md`.
- This repo's `.ezh.toml` currently contains `[spannercg] enabled = true`; it keeps working untouched (see open question Q6 about migrating it).

### 1.4 Validation (`validateMCP`, called from `Config.validate` and `LoadProject`)

- Unknown TOML keys: automatic via existing `DisallowUnknownFields` + `StrictMissingError` handling.
- Empty/blank profile name, blank tag strings, `network` ∉ {`""`, `"local"`, `"remote"`}, empty `command[0]` (reuse `validateSpannerCG` rule), blank `env` keys.
- Project-file rule: literal env values rejected (1.2.8).
- `[mcp] offline` set in `.ezh.toml` is rejected at `LoadProject` (machine safety switch is global-only, same spirit as `[agents.acp] permissions` never being read from the repo).
- Profile names referenced but undefined are **not** a load-time error (a project may rely on a global profile; the error surfaces at resolve time with the merged view).

## 2. Isolation & safety guards

- **Worktree/cwd**: ACP `session/new` already sends the agent's resolved `dir` as `cwd` (the worktree when `--worktree` is used — `startACPAgent` → `createWorktree` → `NewSessionDetailed(ctx, dir, ...)`); Stage 1 keeps this and adds a test asserting the recorded `cwd` is the worktree dir for two parallel worktree agents. MCP server processes are launched **by the consumer** (ACP agent or external agent) in Stage 1, so ezh spawns nothing and writes nothing outside `EZH_HOME`. Per-server `cwd` is consumer-defined in Stage 1; documented consequence: a worktree lacks gitignored scratch state (e.g. `.spannercg/`), so tools that cache locally may re-index — Stage 2's multiplexer owns `cmd.Dir` per connection and can share caches under `Paths.State`.
- **`--offline` / network-deny**: `offline = true` (config.toml) or `--offline` (CLI) filters out every server not marked `network = "local"`; filtered names are journaled and shown as one chat line (names only, never env values). ezh adds **zero** network I/O and no telemetry in this subsystem — the guard only filters what is handed to agents.
- **Hard repo rules re-stated for implementers**: never write outside `config.Paths`; never edit other agents' config files (snippet printing via `ezh mcp config` only); all config resolution happens off the core goroutine (it already does today: `agentMCPServers` runs inside `startACPAgent`, invoked from RPC handlers / drained `:agent` requests, and reads only immutable `s.opts`/`s.project` set in `server.New`); `/clear` keeps using the immutable `acpAgent.mcpServers` snapshot (no config re-read on the session goroutine).
- **Parallel-agent determinism**: resolution is a pure function of immutable inputs; two agents started concurrently compute identical lists. No shared mutable state, no new locks.

## 3. Stage split

### Stage 1 (MVP — this task)

1. Unified `[mcp]` config: types, merge, `${VAR}` expansion, validation (1.1–1.4).
2. Profile/tag + offline filtering in the resolver.
3. ACP passthrough: generalized `agentMCPServers` → resolved list on `session/new` + `/clear` snapshot; journal + chat line.
4. Session-level overrides (`ezh serve/start --mcp-profile/--mcp-offline`) and per-agent override (`--mcp-profile` on `ezh agent acp|rpc`, `:agent acp|rpc`, via `proto.AgentRunParams`).
5. `ezh mcp config` rendering: keep `--server ezh|spannercg|all` byte-compatible, add `--profile`, `--offline`, and `--server <name>`.
6. Docs + tracker updates (same-change rule from `AGENTS.md`).

Out of Stage 1: ezh-launched servers, auditing/permissions on MCP traffic, PTY/RPC server injection, any UI beyond chat/journal lines.

### Stage 2 (optional, future task 25 — stub only)

- **Local multiplexer** (`ezh mcp serve --session <s>`): ezh lazily launches the resolved servers as stdio children (explicit `cmd.Dir` per requesting agent identity, caches under `Paths.State/mcp/...`), aggregates them behind one MCP endpoint. Transport: stdio first (same pattern as `internal/mcp.Run`); a 127.0.0.1 listener with token auth only if stdio proves insufficient (precedent: the Claude IDE bridge in `internal/agent`, `127.0.0.1` + random 128-bit token).
- **Auditing & permission gating**: every `tools/call` journaled to `Paths.State/agents/<id>.jsonl` via the existing `agent.Journal`; gating reuses the per-connection `rpc.Middleware` policy engine (`config.Agents.PolicyForProject`, `internal/server/policy.go`).
- **Lifecycle/health**: spawn-on-first-use, crash restart with backoff, idle reap — all on a dedicated goroutine with the drain pattern of `internal/server/lsp.go` (never on core).
- **Pi RPC consumption**: the Pi JSONL protocol has no `mcpServers` parameter (`docs/pi-rpc.md`), so `pi` would consume the multiplexer through Pi's own MCP client configuration; ezh prints the snippet and never edits Pi's config (hard rule).

## 4. Subtasks (ordered, PR-sized)

### S1 — Config schema, resolver, validation (`internal/config`)

- **Files:** new `internal/config/mcp.go`, `internal/config/mcp_test.go`; touch `internal/config/config.go` (add `MCP MCPCfg` to `Config` and `Project`; call `validateMCP` from `Config.validate` and `LoadProject`; reject `[mcp] offline` in project files). Keep `SpannerCG`/`ResolveSpannerCG` untouched.
- **Contract:** `MCPCfg`, `MCPProfile`, `MCPServerCfg`, `MCPSel`, `ResolvedMCPServer`, `ResolveMCPServers(global, project, sel, getenv)` (rules 1.2.1–1.2.8).
- **Out of scope:** anything in `internal/server`, `cmd/ezh`.
- **Tests (`go test ./internal/config`, also under `CGO_ENABLED=0`):** merge precedence per field; spannercg synthesis and full-replace rule; profile intersection incl. untagged-excluded; offline filter; `IncludeDisabled`; `${VAR}` expansion + unset-var error + literal-value rejection in project TOML; unknown-key errors; sorted determinism; copy-isolation of `Command`/`Env` (mirror `TestSpannerCGDefaultsAndCopies` style).
- **Depends:** none. Merge first.

### S2 — ACP passthrough + snapshot (`internal/server`)

- **Files:** replace `internal/server/spannercg.go` with `internal/server/mcp.go` (generalized `agentMCPServers(profile string, offline bool) []acp.MCPServer` built from `ResolveMCPServers`; keep the function name `agentMCPServers` to minimize churn); `internal/server/session.go` (add `MCP config.MCPCfg`, `MCPProfile string`, `MCPOffline bool` to `Options`; `s.project.MCP` is already loaded by `New` via `config.LoadProject`); `internal/server/acp.go` (`startACPAgent` resolves once, stores on `acpAgent.mcpServers`, journals included/excluded names via `s.journal.Append`, adds one chat line e.g. `mcp: spannercg` / `mcp: offline — skipped x`; `clearSession` unchanged — snapshot only).
- **Wire contract:** unchanged `acp.MCPServer` shape; `Args`/`Env` always non-nil empty slices (existing tests assert `[]string{}`/`[]MCPEnvVar{}`); env sorted by name; servers sorted by name; no `type` field.
- **Out of scope:** per-agent overrides (S3), CLI (S4), RPC/PTY injection.
- **Tests:** extend `internal/server/spannercg_test.go` (rename target: keep the spannercg cases producing byte-identical `acp.MCPServer` expectations; add multi-server, profile-filtered, offline-filtered cases) driven through `TestACPServerHelperProcess` + `EZH_TEST_ACP_MCP_FILE`, asserting both recorded `mcpServers` and recorded `cwd`; `/clear` re-applies the snapshot (session id `s2`, second recorded request identical). `go test -race ./internal/server`.
- **Depends:** S1.

### S3 — Session & per-agent overrides

- **Files:** `cmd/ezh/main.go` (`serveCmd`/`startCmd` flags `--mcp-profile`, `--mcp-offline` → `server.Options`); `internal/proto/proto.go` (`AgentRunParams.MCPProfile string \`json:"mcpProfile,omitempty"\`` — additive, old clients unaffected); `internal/core/agent.go` (`AgentRequest.MCPProfile`, parse `--mcp-profile` in `agentACPArgs`/`agentRPCArgs`, usage strings); `cmd/ezh/agent.go` (`--mcp-profile` flag on `ezh agent acp`/`ezh agent rpc`); `internal/server/agents.go` (handlers pass `in.MCPProfile`); `internal/server/acp.go`/`pirpc.go` signatures accept the profile (RPC agents resolve but pass nothing on the wire yet — used for validation/journal parity later).
- **Precedence:** per-agent flag → project `[mcp].profile` → global `[mcp].profile`. Unknown profile name = hard error at agent start, surfaced in chat/journal.
- **Out of scope:** interactive profile picker; per-server `disable` lists at runtime.
- **Tests:** `internal/core` parser cases; `cmd/ezh` CLI flag plumbing; one `-race` server test starting two ACP agents with different profiles and asserting each recorded `mcpServers` set.
- **Depends:** S1, S2.

### S4 — `ezh mcp config` rendering (`cmd/ezh`)

- **Files:** `cmd/ezh/main.go` (`mcpConfigCmd`: add `--profile <name>`, `--offline`, extend `--server` to accept any resolved server name in addition to `ezh|spannercg|all`; `--server all` now prints ezh + every enabled, profile/offline-filtered server; update `usageLine` and the `usage()` block at the bottom of main.go); `cmd/ezh/main_test.go`.
- **Byte-compat contract:** `--server ezh` output unchanged; `--server spannercg` output unchanged (still prints even when disabled, still works without a session — keep it on the existing `ResolveSpannerCG` path); `--server all` with only `[spannercg]` configured produces today's output.
- **Out of scope:** `--client` expansion for new servers beyond the existing antigravity/agy behavior.
- **Tests:** extend `TestMCPConfigSpannerCGAndAll`; unknown `--server <name>` error lists available names; profile/offline flags filter the snippet.
- **Depends:** S1 (can proceed in parallel with S2/S3).

### S5 — Docs, tracker, hardening

- **Files:** `docs/agents.md` (new "Shared MCP servers" section under MCP bridge; keep SpannerCG section, add migration note; edit in place — `docs/AGENTS.md` shares its inode); `docs/ARCHITECTURE.md` §4.1 SpannerCG paragraph → generalized, §11 config rules; `docs/tasks/README.md` (add task 24 row, bump counts); this file's Progress Log; root `AGENTS.md` note when done.
- **Hardening:** `make check` (vet + CGO and `notreesitter` matrices), `CGO_ENABLED=0 go test ./internal/config ./internal/acp`, `go test -race ./internal/server ./internal/core`, `gofmt -l .`, `make size-check`.
- **Depends:** S1–S4.

**Merge order:** S1 → S2 → S3 → (S4 parallel after S1) → S5. Stage 2 is a separate future task file (25) with its own spec; no Stage 1 code depends on it.

## 5. Key risks & pitfalls

1. **Worktree/cwd mismatch**: MCP servers spawned by agents inherit the agent's cwd (worktree), but gitignored scratch state (`.spannercg/`) is absent there → re-indexing or `ECONNREFUSED`-style confusion. Mitigation: document; do not invent env vars no server reads; Stage 2 multiplexer pins `cmd.Dir` and shared caches.
2. **Context bloat on 35B local models**: every extra server adds tool schemas to the prompt. Mitigation: profile filtering is opt-in-by-design (untagged servers excluded under a profile), `--server all` respects filters, docs recommend one small profile per local model. Optional hard cap is open question Q8.
3. **Parallel startup races**: resolution must stay a pure function of immutable `s.opts`/`s.project`; never add mutable shared cache without a lock; cover with `-race` two-agent-different-profile test.
4. **TOML validation regressions**: `DisallowUnknownFields` means any typo in the new nested `[mcp.servers.*]` schema is a hard load error — mirror `validateSpannerCG` message style (`path: key: ...`) so errors stay greppable; add unknown-key tests for every new field.
5. **Secret leakage**: `${VAR}` values must never appear in journal entries, chat lines, `ezh mcp config` output for project-declared servers, or error messages (name the variable, not the value). Literal values in `.ezh.toml` rejected at load.
6. **Migration edges**: both sections defining `spannercg` (full-replace rule); project `[spannercg] enabled = false` vs global `[mcp]` entry (synthesis only when the `[mcp]` entry is absent); `--server spannercg` printing disabled servers must not leak into `--server all`; `/clear` must reuse the snapshot, not re-resolve (a config edit mid-session must not change a running agent's servers).

## Open design questions (need user decision before implementation)

1. **Cross-section precedence**: `[mcp.servers.spannercg]` fully replacing synthesized `[spannercg]` (proposed) vs per-field merge between the two sections?
2. **Deprecation posture**: keep `[spannercg]` as a first-class alias indefinitely (proposed) vs emit a load-time warning nudging migration?
3. **Untagged servers under an active profile**: exclude them (proposed, strongest context-bloat guard) vs include them by default?
4. **Default `network`** for servers that don't declare it: `"remote"` (fail closed under `--offline`, proposed) vs `"local"`?
5. **Per-agent `--mcp-profile` in Stage 1** (S3: proto + core parser + CLI, proposed) vs defer to Stage 2 and ship session-level flags only?
6. **This repo's `.ezh.toml`**: migrate `[spannercg]` → `[mcp.servers.spannercg]`, or keep `[spannercg]` as the live backwards-compat fixture (proposed)?
7. **Stage 2 transport**: stdio-only multiplexer (proposed) vs also a 127.0.0.1 listener with token auth (precedent: `internal/agent` IDE bridge)?
8. **Context budget guard**: hard cap on resolved server count (e.g. `[mcp] max_servers`) vs guidance-only for small local models?
9. **`ezh mcp config --server all`** with no running session: print servers only (skip the `ezh` entry) or require `--session` as today?

---

**Verification commands for implementers:** `make check`, `gofmt -l .`, `CGO_ENABLED=0 go test ./internal/config ./internal/acp`, `go test -race ./internal/server -run 'TestACPAgent.*MCPServers|TestACPClear'`, `make size-check` (budget ≤ 15 MiB; new code is small).
compact: started (threshold)
compact: done (123,380 -> 27,209 tokens)
