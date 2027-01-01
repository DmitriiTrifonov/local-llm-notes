# 24 — Shared MCP: one declarative server set for all agents

- **Status:** todo
- **Priority:** medium
- **Area:** Agents / MCP / Config / ACP
- **Related:** [23 — SpannerCG MCP Integration](23-spannercg.md) (superseded config path, kept as legacy alias), [09 — Core API & MCP Parity](09-mcp-core-api-parity.md) (tool-schema budget), [19 — Multi-Agent Workspace](19-multi-agent-workspace.md) (parallel agents in worktrees)

## Goal

Replace the single-purpose `[spannercg]` plumbing with a unified, declarative **shared MCP** subsystem: one server registry declared in `config.toml` (`EZH_HOME`) and optionally overridden in `.ezh.toml`, filtered by profiles/tags, passed identically to every ACP agent (`session/new` + `/clear`), and renderable as a standard `mcpServers` snippet for PTY/external agents — with ezh still starting no MCP process itself and never editing another agent's config.

## Current state (verified)

- `config.SpannerCG` (`internal/config/config.go:31`) with `Enabled *bool`, `Command`, `Env`, `Tools`; `ResolveSpannerCG(global, project)` (project `enabled`/`command`/non-empty `tools` win, `env` maps merge, project keys win); `MCPCommand()` defaults to `["spannercg","serve","--mcp"]`; `MCPEnv()` injects `SPANNERCG_MCP_TOOLS` unless already in `Env`.
- `server.Options.SpannerCG` (`internal/server/session.go:44`), set in `cmd/ezh/main.go:410`; `Session.project` loaded via `config.LoadProject(s.dir)` (`session.go:222`).
- `Session.agentMCPServers()` (`internal/server/spannercg.go`) returns exactly one `acp.MCPServer` (`env` sorted by name) when enabled; `startACPAgent` stores it immutably on `acpAgent.mcpServers` (`acp.go:55,201`) and passes it to `cli.NewSessionDetailed` (`acp.go:244`); `clearSession` re-applies `a.mcpServers` (`acp.go:882`).
- `acp.MCPServer{Name,Command,Args,Env}` / `acp.MCPEnvVar` and variadic `NewSessionDetailed` normalize `args`/`env` to arrays and emit no `type` field (`internal/acp/client.go:391-437`).
- `ezh mcp config --server ezh|spannercg|all` (`cmd/ezh/main.go:498-630`); default `--server ezh` output must stay byte-identical; `--server spannercg` prints even when disabled and works without a running session.
- Pi RPC agents (`internal/server/pirpc.go`, `docs/pi-rpc.md`) have **no** MCP concept; PTY agents get MCP only via the printed snippet.
- Worktrees: `Session.createWorktree`/`worktreeDir` (`internal/server/agents.go:260-300`) place them under `Paths.State/worktrees/<session>/<slug>`; ACP agents already run with `dir` = worktree and `session/new` `cwd` = that dir.
- Placeholder precedent: `expandDebugPath` (`internal/server/debug.go:481`) expands `${file}`, `${fileDir}`.
- No `--offline` flag exists anywhere in the repo (grep confirmed).
- Policy/audit precedent: per-connection `rpc.Middleware` (`internal/server/policy.go:36` `guard`), JSONL journal (`s.journal.Append`, e.g. `acp.go` startup).

---

## 1. Configuration hierarchy & schema

### 1.1 New sections (both `config.toml` and `.ezh.toml`)

```toml
[mcp]
default_profile = "small"   # optional; "" = every enabled server
# offline is NOT here — it is a per-run guard (see §2.2)

[mcp.servers.spannercg]     # one table per server, like [databases.<name>]
enabled = true
command = ["spannercg", "serve", "--mcp"]
tags = ["code-search"]
offline_ok = true           # may be passed in --offline runs
[mcp.servers.spannercg.env]
SPANNERCG_MCP_TOOLS = "explore,node"

[mcp.profiles.small]
include = ["spannercg"]     # server names
exclude = []                # optional subtraction applied after include/tags
tags = []                   # optional: servers carrying any of these tags
```

Go shape (new `internal/config/mcp.go`, following the `[databases]`/`[debuggers]` map pattern):

```go
type MCP struct {
    DefaultProfile string                 `toml:"default_profile"`
    Profiles       map[string]MCPProfile  `toml:"profiles"`
    Servers        map[string]MCPServerDef `toml:"servers"`
}
type MCPServerDef struct {
    Enabled   *bool             `toml:"enabled"`
    Command   []string          `toml:"command"`
    Env       map[string]string `toml:"env"`
    Tags      []string          `toml:"tags"`
    OfflineOK bool              `toml:"offline_ok"`
}
type MCPProfile struct {
    Include []string `toml:"include"`
    Tags    []string `toml:"tags"`
    Exclude []string `toml:"exclude"`
}
```

`Config.MCP MCP \`toml:"mcp"\`` and `Project.MCP MCP \`toml:"mcp"\``. Both `Load` and `LoadProject` already use `DisallowUnknownFields`, so typos keep failing loudly.

### 1.2 Merge & selection semantics

- **Per-server merge** (`ResolveMCPServers(global, project MCP) map[string]MCPServerDef`): union of server names; project `enabled`, non-empty `command`, non-empty `tags`, and `offline_ok=true` win; `env` maps merge with project keys winning — deliberately the same rules as `ResolveSpannerCG` so behavior is familiar and testable.
- **Selection** (`SelectMCPServers(m map[string]MCPServerDef, sel MCPSel) ([]string, error)`), deterministic, in this order:
  1. keep servers with `Enabled != nil && *Enabled`;
  2. drop `sel.Disable` names;
  3. if `sel.Only` non-empty: keep only those names (explicit allow-list wins over everything);
  4. if a profile is selected (`sel.Profile`, else `[mcp] default_profile`): keep servers whose name is in `profile.Include` or whose tags intersect `profile.Tags`, then drop `profile.Exclude`;
  5. if `sel.Offline`: keep only `OfflineOK` servers;
  6. sort result by name (deterministic wire/snippet order, same spirit as the existing env-name sort).
- `MCPSel{Profile string, Only, Disable []string, Offline bool}` is built once per session in `server.New` from `Options` (Stage 1: `ezh serve` flags + `[mcp] default_profile`; per-agent selection is an open question, §6).

### 1.3 Explicit enable/disable, migration, compatibility

- `enabled` stays opt-in (`*bool`, disabled by default) — unchanged rule from `[spannercg]`.
- **Legacy alias:** keep `[spannercg]` parsing in both files. New normalization in `internal/config`:
  - `[spannercg]` present, `[mcp.servers.spannercg]` absent → synthesize an `MCPServerDef` named `spannercg`: `enabled` as-is, `command` as-is (default applies later via existing `MCPCommand()` semantics moved into the shared def), `tools` → `env["SPANNERCG_MCP_TOOLS"]` only when `env` lacks that key (exact `MCPEnv()` rule). This keeps this repo's root `.ezh.toml` (`[spannercg] enabled = true`) and `~/.ezh/config/config.toml` working with zero edits.
