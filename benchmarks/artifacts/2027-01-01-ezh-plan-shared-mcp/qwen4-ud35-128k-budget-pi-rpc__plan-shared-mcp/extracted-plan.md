# Task 24 — Shared MCP subsystem (unified MCP server set for all agent kinds)

**Status:** proposal (not started)
**Priority:** high
**Area:** agents, config, server, mcp
**Related:** #23 (SpannerCG MCP, done — the seed of this subsystem), #09 (MCP Core API parity, todo), #19 (multi-agent workspace, in progress — worktree isolation), `docs/ARCHITECTURE.md` §4.1/§11/§12, `docs/agents.md` §SpannerCG

## Goal

Replace the single-purpose `[spannercg]` plumbing with one declarative **shared MCP** subsystem: a named set of MCP servers declared in `config.toml` (global) and `.ezh.toml` (project), filtered by **profiles/tags** so local 35B-class models only receive the tool schemas they need, and delivered consistently to:

- **ACP agents** — via `session/new` `mcpServers` (already wired for SpannerCG in task 23),
- **PTY / external agents** — via the printed snippet from `ezh mcp config` (ezh never edits their config files),
- **Pi RPC agents** — Stage 2 only (the Pi JSONL protocol in `docs/pi-rpc.md` has no `mcpServers` field in `new_session`; Pi would consume a local multiplexer through its own MCP config, printed as a snippet).

Stage 1 is config + resolution + delivery + safety guards. Stage 2 (optional, later) is a local `127.0.0.1`/stdio multiplexer with auditing and permission gating.

## Current state (verified anchors)

| What exists | Where |
|---|---|
| `Config.SpannerCG config.SpannerCG \`toml:"spannercg"\`` | `internal/config/config.go:42` |
| `SpannerCG{Enabled *bool, Command []string, Env map[string]string, Tools string}` + `IsEnabled()`, `MCPCommand()` (default `["spannercg","serve","--mcp"]`), `MCPEnv()` (injects `SPANNERCG_MCP_TOOLS`) | `internal/config/config.go:321-363` |
| `ResolveSpannerCG(global, project)` — project `Enabled`/non-empty `Command`/non-empty `Tools` win; `Env` maps merged, project keys win | `internal/config/config.go:499-519` |
| `validateSpannerCG(path, key, s)` — `command[0]` non-blank, env keys non-blank; called from `Load`/`LoadProject` | `internal/config/config.go:603-616` |
| `Project{Agents, Tasks map[string]Task, SpannerCG}`, `Task{Command, Dir}`; strict `DisallowUnknownFields` decoding, `toml.StrictMissingError` formatting | `internal/config/config.go:64-68, 132-178, 280-298` |
| `Session.agentMCPServers()` — resolves SpannerCG from `s.opts.SpannerCG` + `s.project.SpannerCG`, returns one `acp.MCPServer` with env sorted by name | `internal/server/spannercg.go:22-52` |
| `startACPAgent(command, worktree, permissions)` computes the snapshot once, stores it in `acpAgent.mcpServers` (immutable), calls `cli.NewSessionDetailed(ctx, dir, mcpServers...)`; `clearSession()` reuses the snapshot on `/clear` | `internal/server/acp.go:117-249, 877-890` |
| `acp.MCPServer{Name, Command, Args, Env}` (no `type` field; nil Args/Env normalized to `[]` on the wire), `NewSessionDetailed(ctx, cwd, mcpServers ...MCPServer)` | `internal/acp/client.go:176-199, 407-446` |
| Worktree isolation: `createWorktree` → `git.WorktreeAdd` → dir under `Paths.State/worktrees/<session>/<slug>` (`worktreeDir` validates it stays inside `Paths.State`) | `internal/server/agents.go:260-330` |
| CLI dispatch `MethodAgentACP` → `startACPAgent`; `proto.AgentRunParams{Command, Worktree, Permissions}` | `internal/server/agents.go:124-126`, `internal/proto/proto.go:354-358` |
| `:agent acp` flag parsing (`--worktree/-w`, `--permissions/-p`), `core.AgentRequest{Action, Command, Worktree, Permissions, ID}` | `internal/core/agent.go:13-20, 44, 216-249` |
| `ezh mcp config [--session] [--agent] [--client antigravity\|agy] [--server ezh\|spannercg\|all]` — prints JSON snippets, never edits configs; `--server bogus` → exit 2 | `cmd/ezh/main.go:602-678` |
| `ezh agent acp` CLI flags (`--session/--no-attach/--worktree/--permissions`) | `cmd/ezh/agent.go:107-146` |
| Per-connection policy middleware + approval queue + JSONL journal (`s.journal.Append(agent.Entry{...})`, `state/agents/<id>.jsonl`) — the pattern Stage 2 auditing reuses | `internal/server/policy.go:34-77`, `internal/server/agents.go:464-478` |
| Task runner: `task.Spec{Name, Command, Dir}`, `cmd.Env = append(os.Environ(), r.opt.Env...)` | `internal/task/runner.go:25-29, 154` |
| ezh as MCP **server** for external agents: `mcp.NewServer(client, version)`, `mcp.Run(ctx, client, version)` (`ezh mcp --session ...`) | `internal/mcp/bridge.go:31-48, 943-960` |
| `github.com/modelcontextprotocol/go-sdk v1.0.0` already a direct dependency (used by the bridge) | `go.mod:12` |
| Tests: legacy config table tests; fake-ACP harness (`GO_WANT_SERVER_ACP=1`, `EZH_TEST_ACP_MCP_FILE` records `session/new` params); byte-exact `ezh mcp config` tests; `TestNewSessionDetailedMCPServers` wire tests | `internal/config/spannercg_test.go`, `internal/server/spannercg_test.go:58-123`, `internal/server/acp_test.go:24-104`, `cmd/ezh/main_test.go:151-215`, `internal/acp/client_test.go:343` |
| CI gates: `make check` = vet + `go test ./...` + `CGO_ENABLED=0 go test -tags notreesitter ./...`; `make size-check` ≤ 15,728,640 bytes | `Makefile:35-47` |

Nothing exists yet for: multi-server config, profiles/tags, offline filtering, `${VAR}` env expansion, per-launch MCP selection, or MCP auditing. `internal/pirpc` has no MCP support (confirmed by grep).

---

# Stage 1 — declarative shared MCP set (required now)

## 1. Config schema and merge semantics

### 1.1 Schema (new `[mcp]` section, valid in both `config.toml` and `.ezh.toml`)

```toml
[mcp]
offline = false             # machine/session network-deny filter (OR-merged, see 2.2)
default_profile = ""        # optional; applied when nothing selects a profile

[mcp.profiles]
local = ["spanner"]         # profile = list of tags; "*" selects every enabled server
full  = ["*"]

[[mcp.servers]]
name = "spannercg"          # required, unique per level, used as the wire name
enabled = true              # *bool; DEFAULT DISABLED (mirrors [spannercg].enabled)
command = ["spannercg", "serve", "--mcp"]   # Command[0]=binary, rest=args (same convention as SpannerCG.Command)
env = { PATH = "${PATH}" }  # values support ${VAR} and ${VAR:-default} expansion
tags = ["spanner", "db"]    # what profiles select on
offline_safe = false        # may be delivered when offline filtering is active
```

Go types (new file `internal/config/mcp.go`):

```go
type MCPServer struct { // one [[mcp.servers]] entry
    Name        string            `toml:"name"`
    Enabled     *bool             `toml:"enabled,omitempty"`
    Command     []string          `toml:"command,omitempty"`
    Env         map[string]string `toml:"env,omitempty"`
    Tags        []string          `toml:"tags,omitempty"`
    OfflineSafe bool              `toml:"offline_safe,omitempty"`
}

type MCP struct {
    Offline        bool                `toml:"offline,omitempty"`
    DefaultProfile string              `toml:"default_profile,omitempty"`
    Profiles       map[string][]string `toml:"profiles,omitempty"`
    Servers        []MCPServer         `toml:"servers,omitempty"`
}

// ResolvedMCPServer is ready for the wire; Command keeps the
// Command[0]=binary convention, Env is already expanded.
type ResolvedMCPServer struct {
    Name    string
    Command []string
    Env     map[string]string
    Tags    []string
}

type MCPResolveOptions struct {
    Profile string         // explicit selection; "" falls back to DefaultProfile
    Offline bool           // OR-ed with MCP.Offline by the caller
    Getenv  func(string) string // ${VAR} source; nil => OSEnv.Getenv
}

func NormalizeMCPServers(m MCP, legacy SpannerCG) (MCP, error) // legacy synthesis + duplicate check
func ResolveMCPServers(global, project MCP, opts MCPResolveOptions) ([]ResolvedMCPServer, error)
```

`Config` gains `MCP MCP \`toml:"mcp"\`` and `Project` gains the same field. Because decoding is strict (`DisallowUnknownFields`), every new key must exist on the struct — the existing unknown-key regression tests (`internal/config/config_test.go` policy-key tests) must keep passing.

### 1.2 Enable/disable semantics (explicit, two-level)

- A server is delivered **only if `enabled = true`** after merging. Default-disabled matches `[spannercg]` (`IsEnabled()` requires non-nil `true`) and the repo's opt-in culture (no default agent, presets only expand explicit names).
- Per-field merge, global ← project, matched by `name`, mirroring `ResolveSpannerCG` exactly:
  - `enabled`, `offline_safe`: project `*bool` wins when non-nil, else inherit;
  - `command`: project wins when non-empty;
  - `env`: maps merged, project keys win;
  - `tags`: project wins when non-empty;
  - servers present at only one level pass through unchanged;
  - duplicate `name` **within one level** → validation error; the same name across levels → merge (not an error).
- Removing a globally-enabled server from a project: `[[mcp.servers]] name = "x" enabled = false` with no other fields.

### 1.3 Profiles / tags (context-bloat guard for local models)

Selection precedence, highest first:

1. per-launch `--mcp-profile <name>` (`:agent acp`, `ezh agent acp`, future RPC form);
2. session flag `ezh serve/start --mcp-profile <name>` → `server.Options.MCPProfile`;
3. `EZH_MCP_PROFILE` env (read by `cmd/ezh/agent.go` into `AgentRunParams.MCPProfile`, and by the server for in-session launches);
4. `[mcp] default_profile`;
5. none → **all enabled servers** (backwards-compatible default; see Open Question 1).

Rules:

- Profile value is a tag list; `"*"` selects every enabled server.
- A server is selected when its `tags` intersect the profile's tag list. Untagged servers are reachable only via `"*"` or no profile (documented).
- Unknown profile name → resolve error listing defined profiles.
- A profile whose tags match zero enabled servers → resolve error (typo guard).
- `ezh mcp config --profile <name>` applies the same filtering to printed snippets.

### 1.4 Env merging, expansion, secret hygiene

- Merge as above (project keys win), then **expand** `${VAR}` / `${VAR:-default}` from the process environment at resolve time (`opts.Getenv`, default `OSEnv`). Unresolved `${VAR}` → error naming the **variable only**, never a value.
- Expansion happens off the core goroutine everywhere (resolve is called from `startACPAgent`'s goroutine and from CLI code — never from core).
- **Secret hygiene rules:**
  - Committed `.ezh.toml` may not carry literal secret-shaped env values: validation rejects keys matching `(?i)(token|secret|password|apikey|api_key|passwd)` whose value does not contain `${` (project level only; global `config.toml` is machine state and stays allowed, like today's `[spannercg.env]`). Error vs warning is Open Question 2.
  - The action journal and all warnings record server **names only**, never env values.
  -
