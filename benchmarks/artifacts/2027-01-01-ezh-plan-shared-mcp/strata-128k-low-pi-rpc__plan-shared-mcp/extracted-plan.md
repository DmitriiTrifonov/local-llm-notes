## 1. Goal

Replace the single-purpose `[spannercg]` plumbing with one declarative **shared MCP registry** that every agent kind can consume from one source of truth:

- **ACP agents** (today): ezh resolves the registry and passes it in `session/new` `mcpServers` (`acp.Session.NewSessionDetailed`), re-applying the immutable snapshot on `/clear`.
- **PTY / external agents** (today): humans paste the JSON printed by `ezh mcp config`.
- **Pi RPC agents** (future): the `internal/pirpc` protocol has **no MCP surface today** (verified: no `mcp` anywhere in `docs/pi-rpc.md` or `internal/pirpc`), so Stage 2 only defines how the local multiplexer could be consumed (Section 6).

Stage 1 is config + filtering + delivery. Stage 2 (optional, later) is a local `127.0.0.1`/stdio multiplexer with auditing, permissions, lifecycle and native `cwd`.

---

## 2. Current state (verified facts this plan builds on)

| Piece | Reality today |
|---|---|
| Config | `config.SpannerCG{Enabled *bool, Command []string, Env map[string]string, Tools string}` in `Config.SpannerCG` and `Project.SpannerCG` (`internal/config/config.go`). `Load`/`LoadProject` use `toml.NewDecoder` + `DisallowUnknownFields`; `validateSpannerCG` rejects empty `command[0]` / blank env keys. |
| Merge | `config.ResolveSpannerCG(global, project)`: project `enabled`/`command`/non-empty `tools` win, `env` maps merge project-wins; `MCPCommand()` defaults to `["spannercg","serve","--mcp"]`; `MCPEnv()` injects `SPANNERCG_MCP_TOOLS` unless explicitly present in `env`. |
| Server | `Session.agentMCPServers()` (`internal/server/spannercg.go`) resolves `s.opts.SpannerCG` + `s.project.SpannerCG`, builds one `acp.MCPServer{Name:"spannercg",…}` with env sorted by name. `startACPAgent` (`internal/server/acp.go`) computes it **before** publishing the agent, stores it immutably on `acpAgent.mcpServers`, passes it to `cli.NewSessionDetailed(ctx, dir, mcpServers…)`; `clearSession` re-uses `a.mcpServers` only (never re-reads config). |
| Wire | `acp.MCPServer{Name, Command, Args, Env []MCPEnvVar}`; `NewSessionDetailed` forces `args`/`env` to `[]`, no `type` field. The ACP wire format has **no `cwd` field** — a real constraint for isolation (Section 4). |
| Worktrees | `Session.createWorktree(name)` (`internal/server/agents.go`) creates `Paths.State/worktrees/<session>/…`; both `startACPAgent` and `startRPCAgent` (`pirpc.go`) run the agent in that `dir`. |
| CLI | `mcpConfigCmd` (`cmd/ezh/main.go`) supports `--session/--agent/--client antigravity\|agy/--server ezh\|spannercg\|all`; `--server ezh` output must stay byte-for-byte identical (task 23 acceptance criterion). `serveCmd` is the only place `server.Options` is built for a real session (`SpannerCG: cfg.SpannerCG`); `ezh start` re-execs `ezh serve --headless`. |
| Session wiring | `server.Options.SpannerCG` (`internal/server/session.go`); `Session.project` loaded once in `New` via `config.LoadProject(s.dir)`; `config.Task{Command, Dir}` exists for `.ezh.toml` tasks. |
| Guardrails | `ezh mcp` stdio bridge = `internal/mcp/bridge.go` `NewServer(client, version)` over `internal/rpc.Client` with per-connection policy middleware. No `--offline`/network-denial concept exists anywhere in the codebase (verified by grep) — it is **(new)** here. |
| Tests | `internal/server/spannercg_test.go` drives a fake ACP agent (`TestACPServerHelperProcess` in `acp_test.go`) that records `session/new` params to `EZH_TEST_ACP_MCP_FILE`; `cmd/ezh/main_test.go` asserts byte-exact snippets. |

---

## 3. Configuration schema (Stage 1)

### 3.1 New `[mcp]` section, valid in both `config.toml` and `.ezh.toml`

```toml
[mcp]
offline = false            # (new) strict mode, see §4.2
profile = "full"           # default profile name; "" = no filtering

[mcp.servers.github]       # any stdio MCP server
enabled = true
command = ["npx", "-y", "@modelcontextprotocol/server-github"]
env = { GITHUB_TOKEN = "${GITHUB_TOKEN}" }   # indirection only, see hygiene
tags = ["code-hosting", "context"]
cwd = "$session"           # $session | $worktree | $home | absolute path
local = false              # true = guaranteed no outbound network

[mcp.profile.minimal]      # context-bloat guard for local LLMs
tags = ["context"]         # include servers having >=1 of these tags
exclude = ["github"]       # hard remove by name

[mcp.servers.spannercg]    # optional overlay on the legacy [spannercg] entry
local = true               # e.g. only valid for local Spanner Omni
```

New types in `internal/config` **(new)**:

- `type MCP struct { Offline *bool; Profile string; Servers map[string]MCPServer; Profiles map[string]MCPProfile }`
- `type MCPServer struct { Enabled *bool; Command []string; Env map[string]string; Tags []string; Cwd string; Local bool }`
- `type MCPProfile struct { Tags []string; Exclude []string }`
- `Config.MCP MCP` and `Project.MCP MCP` (parallel to the existing `SpannerCG` fields, which **stay**).

### 3.2 Hierarchy and merge rules

Precedence, mirroring `ResolveSpannerCG` semantics exactly:

1. **Global** `config.toml` (`$EZH_HOME/config/config.toml`).
2. **Project** `.ezh.toml`: per-server field overlay — project `enabled` (when non-nil), `command`, non-empty `tags`, non-empty `cwd`, `local` override win; `env` maps merge with project keys winning. Unknown server names in project are **added** (project may declare servers global doesn't know).
3. **Session/agent**: profile selection only (not server fields), see 3.4.

New entry point **(new)**:

```go
// ResolveMCPServers merges global+project [mcp], folds in the legacy
// [spannercg] entry, applies profile/tag filtering and the offline guard,
// and returns servers sorted by name (deterministic wire output).
func ResolveMCPServers(global, project MCP, legacy SpannerCG, profile string, offlineEnv bool) ([]ResolvedServer, error)
```

with `type ResolvedServer struct { Name string; Command []string; Env map[string]string; Cwd string; Local bool }` (copies only — same copy-isolation rules `ResolveSpannerCG`/`spannercg_test.go` already enforce).

### 3.3 `enable`/`disable` semantics and `[spannercg]` migration

- `enabled *bool`: nil = inherit from the lower layer; explicit `true`/`false` wins. A server is delivered iff resolved enabled. Default (nil everywhere) = **disabled**, same as today's `[spannercg]`.
- **Legacy bridge:** the legacy `[spannercg]` block is treated as a synthetic server named `spannercg` built from `ResolveSpannerCG(global.SpannerCG, project.SpannerCG)` (command default `["spannercg","serve","--mcp"]`, `SPANNERCG_MCP_TOOLS` injection preserved). If `[mcp.servers.spannercg]` exists, it overlays the legacy entry field-by-field (`enabled` overlay wins over legacy `enabled`; legacy `env`/`command`
