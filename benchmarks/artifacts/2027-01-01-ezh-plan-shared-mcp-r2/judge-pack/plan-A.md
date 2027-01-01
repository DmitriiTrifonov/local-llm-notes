## Goal

Replace the single-purpose `[spannercg]` wiring with a unified, declarative **shared MCP** subsystem: one server set declared in `config.toml` / `.ezh.toml`, filtered by profiles/tags, passed to every ACP agent in `session/new` `mcpServers` (and re-applied on `/clear`), and rendered for PTY/external agents via `ezh mcp config` — so parallel agents (separate git worktrees) share tooling without per-agent config edits, prompt bloat, or secret leakage.

## Current state (verified)

- `config.SpannerCG` (`internal/config/config.go`) supports `enabled *bool`, `command`, `env`, `tools`; `ResolveSpannerCG(global, project)` merges layers (project `enabled`/`command`/non-empty `tools` win; `env` maps merge, project keys win); `MCPCommand()` defaults to `["spannercg","serve","--mcp"]`; `MCPEnv()` injects `SPANNERCG_MCP_TOOLS` unless `env` already has it. `validateSpannerCG` rejects blank `command[0]`/env names; both `Config.validate` and `LoadProject` call it. Both `Config` and `Project` carry `SpannerCG` with `toml:"spannercg"`, decoded with `DisallowUnknownFields`.
- `server.Options.SpannerCG` (`internal/server/session.go`) is wired from `cfg.SpannerCG` in `cmd/ezh/main.go`; `Session.project` is loaded once in `New` via `config.LoadProject(s.dir)`.
- `server.agentMCPServers()` (`internal/server/spannercg.go`) resolves config, sorts env by name, returns one `acp.MCPServer{Name:"spannercg",...}` or nil.
- `startACPAgent` (`internal/server/acp.go`) creates the worktree dir first (`s.createWorktree`), then snapshots `mcpServers := s.agentMCPServers()` into the immutable `acpAgent.mcpServers` field before agent publication, and calls `cli.NewSessionDetailed(ctx, dir, mcpServers...)`. `clearSession` reuses only `a.mcpServers` — it never re-reads config. `acp.NewSessionDetailed` (`internal/acp/client.go`) normalizes nil `Args`/`Env` to `[]` and sends `{"cwd", "mcpServers"}` with no `type` field.
- `ezh mcp config --server ezh|spannercg|all` (`cmd/ezh/main.go` `mcpConfigCmd`): `--server ezh` is the default and byte-frozen (task 23 acceptance); the spannercg/all path loads `config.Resolve(config.OSEnv)` → `config.Load(p.ConfigFile())` → `config.LoadProject(".")` → `config.ResolveSpannerCG`, prints `{"mcpServers": {...}}` via `json.Encoder`+`SetIndent("", "  ")`; `--server spannercg` prints even when disabled and without a session; `--server all` adds spannercg only when enabled; `--client antigravity|agy` prints `agy mcp add ...` for ezh, JSON otherwise.
- Pi RPC (`internal/server/pirpc.go` `startRPCAgent`, `docs/pi-rpc.md`) has **no MCP surface** today; PTY agents get `EZH_SESSION`/`EZH_AGENT_ID` env only and use printed snippets.
- The MCP Go SDK (`github.com/modelcontextprotocol/go-sdk/mcp`) is already linked via `internal/mcp/bridge.go` (`NewServer`, `Run`) — Stage 2 needs no new dependency.

---

## Stage 1 (MVP) design

### 1. Configuration schema

New `[mcp]` section in **both** `Config` (`config.toml`) and `Project` (`.ezh.toml`), mirroring the map-section precedent of `[databases.<name>]`/`[debuggers.<name>]`:

```toml
[mcp]
default_profile = "coding"          # optional; empty = no profile filtering

[mcp.profile.coding]                # a profile is a named tag set
tags = ["db", "code-search"]

[mcp.servers.github]
enabled = true                      # *bool; default false at every layer (SpannerCG precedent)
command = ["npx", "-y", "@mcp/server-github"]
env = { GITHUB_TOKEN = "$GITHUB_TOKEN" }   # $VAR/${VAR} expanded from process env at resolve time
tags = ["code-search"]
allow_offline = true                # *bool; may be passed when offline mode is on
```

New types in `internal/config/mcp.go` (new file):

```go
type MCP struct {
    DefaultProfile string                 `toml:"default_profile"`
    Profiles       map[string]MCPProfile  `toml:"profile"`
    Servers        map[string]MCPServer   `toml:"servers"`
}
type MCPProfile struct{ Tags []string `toml:"tags"` }
type MCPServer struct {
    Enabled      *bool             `toml:"enabled"`
    Command      []string          `toml:"command"`
    Env          map[string]string `toml:"env"`
    Tags         []string          `toml:"tags"`
    AllowOffline *bool             `toml:"allow_offline"`
}
```

`Config.MCP MCP \`toml:"mcp"\`` and `Project.MCP MCP \`toml:"mcp"\``. `SpannerCG`/`ResolveSpannerCG` stay untouched (byte-compat + tests).

### 2. Merge hierarchy & resolution

Pure function, no I/O (safe on any goroutine):

```go
type ResolveSel struct {
    Profile   string             // per-agent flag > session env; "" falls back to section defaults
    Workspace string             // consuming agent's dir (worktree dir when --worktree)
    Offline   bool
    Getenv    func(string) string
}
type ResolvedServer struct{ Name string; Command, Env map[string]string; Tags []string }
func ResolveMCP(global, project MCP, legacy SpannerCG, sel ResolveSel) ([]ResolvedServer, error)
```

Per-name effective server = **global → project → (name "spannercg" only) legacy `[spannercg]` as base layer**, with `[mcp.servers.spannercg]` merged **on top** of the legacy base. Field rules (consistent with `ResolveSpannerCG`):

| Field | Rule |
|---|---|
| `enabled` | `*bool`; non-nil wins (project, then new-section-over-legacy) |
| `command` | non-empty slice wins (copied) |
| `env` | maps merge, higher layer's keys win |
| `tags` | non-empty **replaces** (never merges — predictable filtering) |
| `allow_offline` | `*bool`; non-nil wins |

Legacy `[spannercg]` base layer replicates today's semantics exactly: `tools` → `SPANNERCG_MCP_TOOLS` unless `env` already has it (same as `MCPEnv()`); `enabled` default false; command default `["spannercg","serve","--mcp"]` applied only when no layer set `command`. If both legacy and `[mcp.servers.spannercg]` exist, the new section wins per field and `ezh doctor` prints a deprecation notice (snippet-only migration guidance; ezh never rewrites either file).

Post-merge pipeline (deterministic): filter `enabled` → filter offline (`Offline` excludes servers without effective `allow_offline = true`) → filter by profile → expand `$VAR`/`${VAR}` env refs and command args via `sel.Getenv` (missing var = resolve error) → substitute `{workspace}` token in args/env with `sel.Workspace` → **sort by server name** (matches the existing env-by-name sorting; Go marshals JSON maps key-sorted, so `ezh mcp config` output is deterministic too).

Resolve errors (unknown profile name, enabled server with no `command` anywhere, missing env var, unknown `{token}`) **fail fast**: ACP agent start returns the error (`startACPAgent` already propagates errors to `c.Warn`/CLI exit), `ezh mcp config` exits non-zero, `ezh doctor` lists them. One rule, no silent skips.

### 3. Profiles / tags (context-bloat control)

- Inclusion rule: server included iff effectively `enabled` **and** (no profile selected **or** `tags(server) ∩ tags(profile) ≠ ∅`, with profile tag `"*"` matching all).
- When a profile is active, **untagged servers are excluded** — opt-in by tag is the anti-bloat default for small local models. (Open question Q1.)
- Selection precedence (first non-empty wins): `--mcp-profile` flag on agent start → `EZH_MCP_PROFILE` env (session-level, read in `cmd/ezh` at session start into `Options.MCPProfile`) → project `.ezh.toml [mcp] default_profile` → global `[mcp] default_profile` (last two handled inside `ResolveMCP` when `sel.Profile == ""`).
- `ezh mcp config --profile <name>` lets users preview the exact server set an agent would receive.

### 4. Env merging & secret hygiene

- `$NAME`/`${NAME}` indirection is the committed-config mechanism: `.ezh.toml` holds references only; real values live in the machine environment.
- Expansion happens **in memory only** for ACP wire values (`acp.MCPServer.Env`); `ezh mcp config` snippets print the **raw reference text** (never expanded), so secrets never land in shell history/files. Documented contract: printed snippets expect the consuming agent's environment to provide the referenced vars.
- Journal/transcript log **server names only**, never env values (`s.journal.Append(agent.Entry{...})` stays names-only).
- Hard rules honored: ezh writes nothing outside `config.Paths`; it never edits another agent's MCP config — `ezh mcp config` only prints; all resolution/I/O stays off the `core` goroutine (config resolve is pure; the existing `startACPAgent`/`clearSession` off-core pattern is preserved).

### 5. Isolation & safety guards

- **Worktree/cwd isolation:** MCP servers are launched by the *consumer*, not ezh (unchanged from task 23). ACP `session/new` already passes the agent's `cwd` (worktree dir under `Paths.State/worktrees/<session>/` when `--worktree`), so cwd-relative server config resolves per worktree. Stage 1 adds the `{workspace}` token (args/env) expanded per agent to its own dir, so servers needing explicit roots get per-worktree values from one declarative list. Unknown `{...}` tokens are validation errors.
- **Offline guard:** `EZH_MCP_OFFLINE=1` (session env → `Options.MCPOffline`) or per-agent exclusion is declarative filtering only: unapproved (non-`allow_offline`) servers are not passed, and the exclusion is logged to the agent transcript. ezh itself makes no outbound calls and has no telemetry (documented). True per-request enforcement lands with the Stage 2 proxy — Stage 1 docs must say so explicitly.
- **`/clear` immutability:** unchanged — `clearSession` keeps reusing the `a.mcpServers` snapshot computed once in `startACPAgent` (now possibly multi-server), never re-reading `s.project`/`s.opts` off the agent goroutine.
- **Parallel-startup races:** `ResolveMCP` is pure; the snapshot is stored before agent publication (existing pattern); `-race` tests cover two agents in two worktrees.

### 6. CLI surface

- `ezh mcp config`: `--server ezh` byte-identical (default); `--server spannercg` unchanged semantics (prints even when disabled, works without a session); `--server all` now includes `ezh` (when a session resolves) **plus every effectively-enabled shared server**, sorted; new `--server <name>` prints any declared server (even disabled, like spannercg; `spannercg` stays valid even when undeclared, using legacy defaults); new `--profile <name>` filter. Unknown server/profile → usage + exit 2.
- `:agent acp [--mcp-profile <name>]` and `ezh agent acp --mcp-profile <name>`: additive wire field `proto.AgentRunParams.MCPProfile` (`mcp_profile,omitempty`), `core.AgentRequest.MCPProfile`, usage string update in `internal/core/agent.go` (`agentUsage`).
- `ezh doctor`: `[mcp]` resolve check + legacy-coexistence deprecation notice.
- `:agent rpc` does **not** get the flag in Stage 1 (no MCP surface in `internal/pirpc`); see Stage 2.

---

## Stage 2 (optional, later) — local MCP multiplexer

Stub only; do not build in this task.

- `ezh mcp proxy --session <s> [--agent <id>]`: ezh launches the configured servers itself and exposes them through one local endpoint — Unix socket under `Paths.Run` (with the existing `Paths.SocketPath` `$TMPDIR` fallback + pointer file) or `127.0.0.1` TCP with a random token, following the `internal/agent/ide.go` Claude-bridge precedent. Merged tool lists need name prefixing (`<server>__<tool>`).
- Per-request **auditing** to the existing journal (`state/agents/<id>.jsonl` via `s.journal.Append`) and **permission gating** reusing the `config.Agents` allow/ask/deny policy shape (`PolicyFor`/`PolicyForProject`); approvals can route through the existing approvals/`ui.ask` queue.
- **Lifecycle/health:** lazy spawn per upstream, restart on crash, idle shutdown; all process I/O off the core goroutine (same rule as LSP/git/db drains).
- **Offline enforcement becomes real here:** proxy refuses non-loopback upstreams.
- **Pi RPC consumption:** `internal/pirpc` has no MCP surface; either a pi extension config pointing at the proxy or an injected env var (`EZH_MCP_PROXY=<endpoint>`) in `pirpc.Start`'s `Env` list (which already carries `EZH_SESSION`/`EZH_AGENT_ID`). Decide in a spike (Open question Q7).
- Size: the MCP Go SDK is already linked (`internal/mcp/bridge.go`), so no new dependency; still run `make size-check` (≤ 15 MB budget).

---

## Subtask breakdown (ordered, PR-sized)

### S1.1 — Config schema, resolution, validation

- **Files:** new `internal/config/mcp.go`; `internal/config/config.go` (add `Config.MCP`, `Project.MCP`, `validateMCP` wired into `Config.validate` and `LoadProject` beside the existing `validateSpannerCG` calls); new `internal/config/mcp_test.go`.
- **Contract:** `MCP`/`MCPProfile`/`MCPServer` types, `ResolveMCP(global, project, legacy, ResolveSel) ([]ResolvedServer, error)`, `validateMCP(path, key, section)` with `path: key`-style errors matching `validateSpannerCG`.
- **Out of scope:** server/CLI wiring; any change to `ResolveSpannerCG`/`SpannerCG`.
- **Tests:** merge precedence per field; legacy+`[mcp.servers.spannercg]` coexistence (new wins per field, env merged, `tools`→`SPANNERCG_MCP_TOOLS`); default-disabled; profile/tag filtering incl. `"*"` and untagged-excluded; offline filtering; `$VAR` expansion + missing-var error; `{workspace}` substitution; unknown-token and blank-name validation; `DisallowUnknownFields` rejects typos; copy-isolation (no aliasing of input maps/slices, mirroring `TestSpannerCGDefaultsAndCopies`). Run `go test ./internal/config` and `CGO_ENABLED=0 go test -tags notreesitter ./internal/config`.
- **Depends:** nothing. **Merge first.**

### S1.2 — Server wiring: ACP passthrough, snapshot, worktree dir

- **Files:** new `internal/server/mcp.go` (replacing `spannercg.go`, whose single function moves here); `internal/server/session.go` (`Options`: add `MCP config.MCP`, `MCPProfile string`, `MCPOffline bool`; keep `SpannerCG`); `internal/server/acp.go` (`startACPAgent` computes servers after the worktree dir is known, fails fast on resolve error, stores snapshot, logs `mcp: <names>` via `a.line` + names-only journal entry); `internal/server/agents.go` (call-site updates); `cmd/ezh/main.go` (wire `MCP: cfg.MCP`, `MCPProfile`/`MCPOffline` from env at session start); rename/extend `internal/server/spannercg_test.go` → `internal/server/mcp_test.go`.
- **Contract:** `func (s *Session) agentMCPServers(dir, profile string) ([]acp.MCPServer, error)`; env sorted by name; servers sorted by name; empty result → wire `[]` (existing `NewSessionDetailed` normalization); `clearSession` untouched.
- **Out of scope:** per-agent profile flag (S1.3); PTY/RPC injection; CLI rendering.
- **Tests:** extend `TestACPAgentSpannerCGMCPServers` cases (must stay green via the `TestACPServerHelperProcess` fake + `EZH_TEST_ACP_MCP_FILE` recording, `GO_WANT_SERVER_ACP=1`); multi-server ordering; profile filtering; offline exclusion; two agents in two worktrees asserting per-agent `cwd` and `{workspace}` expansion in recorded `session/new`; resolve error fails start; `go test -race ./internal/server`.
- **Depends:** S1.1.

### S1.3 — Profile selection plumbing

- **Files:** `internal/proto/proto.go` (`AgentRunParams.MCPProfile`); `internal/core/agent.go` (`AgentRequest.MCPProfile`, parse `--mcp-profile <name>` in the `acp` branch, update `agentUsage`); `internal/server/agents.go` (proto handler at `MethodAgentACP` + queued-start drain + `acpRun` pass-through); `cmd/ezh/agent.go` (`agentACPCmd` flag); `internal/server/acp.go` (profile arg precedence: flag > `s.opts.MCPProfile`).
- **Contract:** additive JSON field `mcp_profile,omitempty` on `agent.acp`; unknown profile → fast error from `ResolveMCP`.
- **Out of scope:** `:agent rpc`/`ezh agent rpc` flag; any UI picker; ACP agent-side behavior.
- **Tests:** core `:agent acp --mcp-profile` parsing (incl. usage failure); server integration asserting the selected profile reaches the recorded `session/new`; CLI flag test; `-race`.
- **Depends:** S1.2.

### S1.4 — Unified `ezh mcp config` rendering + doctor

- **Files:** `cmd/ezh/main.go` (`mcpConfigCmd`, `doctorCmd`); extend `cmd/ezh/main_test.go`.
- **Contract:** `--server ezh|spannercg|all` behavior frozen (task 23 acceptance: default output byte-for-byte unchanged; `--server spannercg` works without a session and when disabled); new `--server <name>` (any declared server, prints even when disabled) and `--profile <name>`; snippets print raw env references and literal `{workspace}`; resolve errors → non-zero exit; doctor lists `[mcp]` problems + legacy deprecation.
- **Out of scope:** editing any agent config (snippet printing only, per hard rule); Stage 2 proxy commands.
- **Tests:** `TestMCPConfigSpannerCGAndAll` stays byte-exact; new cases: multi-server `all`, `--server <name>`, unknown name (exit 2), `--profile` filter, unexpanded `$VAR` in output, doctor warning with both `[spannercg]` and `[mcp.servers.spannercg]`.
- **Depends:** S1.1 (may land in parallel with S1.2).

### S1.5 — Docs & tracker sync

- **Files:** `docs/ARCHITECTURE.md` (§4.1 new "Shared MCP servers" subsection next to the SpannerCG paragraph; §11 `[mcp]` example + rules), `docs/agents.md` (new §Shared MCP; keep §SpannerCG with a migration note — remember `docs/AGENTS.md` shares its inode, edit in place), root `AGENTS.md` (SpannerCG bullet → shared MCP bullet), new `docs/tasks/24-shared-mcp.md`, `docs/tasks/README.md` (board row + counts).
- **Out of scope:** code.
- **Depends:** S1.1–S1.4 (docs may land incrementally; final sync here).

### Stage 2 stubs (sequencing only)

- **S2.1** spike: proxy transport decision (Unix socket under `Paths.Run` vs `127.0.0.1`+token per `internal/agent/ide.go`), tool-name prefixing, audit format.
- **S2.2** implement proxy: lifecycle/health, policy gating via `config.Agents` policies, offline enforcement, journal auditing; all I/O off core.
- **S2.3** pi RPC consumption (`pirpc.Start` env injection or pi extension config) + `:agent rpc --mcp-profile`.

**Merge order:** S1.1 → S1.2 → S1.3 → S1.4 → S1.5 (S1.4 may parallel S1.2/S1.3 after S1.1). Every subtask: `make check` (vet + CGO + `CGO_ENABLED=0`/`notreesitter` matrices), `go test -race ./internal/server`, `gofmt -l .`; final task gate adds `make size-check`.

---

## Acceptance Criteria

- [ ] `[mcp]` parses/validates in `config.toml` and `.ezh.toml`; `ResolveMCP` implements the layer rules, profile/tag filtering, offline filtering, `$VAR`/`{workspace}` expansion, name-sorted deterministic output, and fails loudly on broken config.
- [ ] Existing `[spannercg]` behavior is unchanged (repo `.ezh.toml` keeps working as-is); legacy + `[mcp.servers.spannercg]` coexist with the documented precedence and a doctor deprecation notice.
- [ ] ACP `session/new` sends the filtered server set (sorted, `args`/`env` always arrays, no `type` field) at start and `/clear`; `/clear` uses only the immutable snapshot; worktree agents get worktree-rooted `{workspace}`/`cwd`.
- [ ] `ezh mcp config --server ezh` output is byte-identical to today; `--server spannercg|all` keep task-23 semantics; new `--server <name>`/`--profile` work; snippets never contain expanded secrets.
- [ ] `EZH_MCP_PROFILE`/`EZH_MCP_OFFLINE` and `--mcp-profile` plumb through `:agent acp`, `ezh agent acp`, and session start.
- [ ] Docs (`ARCHITECTURE.md`, `agents.md`/`AGENTS.md` inode pair, root `AGENTS.md`) and `docs/tasks/README.md` updated; `make check` and `gofmt -l .` pass.

## Risks & pitfalls

1. **Worktree/cwd mismatch:** `{workspace}` must expand to the agent's worktree dir, not `s.dir`; compute the snapshot *after* `createWorktree` in `startACPAgent` (the current call order already allows this) and test two worktrees under `-race`.
2. **Context bloat on local 35B models:** profile filtering must exclude untagged servers when a profile is active; provide `ezh mcp config --profile` preview; keep recommending SpannerCG-style tool narrowing (`SPANNERCG_MCP_TOOLS`).
3. **Parallel startup races:** resolution is pure and the snapshot is published before the agent; never re-read config in `clearSession` (task 23 rule); guard with `-race`.
4. **TOML validation regressions:** `DisallowUnknownFields` means the struct fields must land before any doc example works; keep `validateSpannerCG` and its error strings untouched; new errors must include `path: key` like existing ones.
5. **Secret leakage:** snippets print raw references; journal/transcript log names only; expansion is in-memory for the ACP wire only.
6. **Migration edges:** `enabled` defaults false everywhere; `--server spannercg` must still print when disabled and when undeclared; the repo's own `.ezh.toml` (`[spannercg] enabled = true`) and `spannercg.json` must keep working unmodified.
7. **Offline is declarative in Stage 1** — docs must not imply ezh enforces network policy until the Stage 2 proxy exists.

## Open design questions (need user decision)

1. **Untagged servers under an active profile:** exclude (proposed default) or include?
2. **`{workspace}` token name** — acceptable, or prefer `{worktree}` given the worktree distinction?
3. **Offline trigger:** `EZH_MCP_OFFLINE=1` env only (proposed), or also `ezh start --offline` / `[mcp] offline = true`?
4. **Legacy `[spannercg]` sunset:** permanent alias (proposed for now) vs. removal milestone with an `ezh mcp migrate` helper?
5. **Should `--server all` default to the session's resolved profile**, or require an explicit `--profile` to filter?
6. **Stage 2 transport:** Unix socket under `Paths.Run` vs `127.0.0.1` TCP + random token (ide.go precedent)?
7. **Pi consumption path:** proxy env injection into `pirpc.Start` vs pi extension config — decide in the S2.1 spike.
